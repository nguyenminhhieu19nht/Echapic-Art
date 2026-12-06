#!/usr/bin/env python3
"""Early-warning compatibility test for the local mobile editor.

Verifies the ComfyUI nodes, inputs and outputs the editor binds to against a
running server's /object_info, validates workflow.json link integrity, checks
the node set of every editor mode, and probes the QwenImageDiffsynthControlnet
regression in the bundled ComfyUI source.

Exit codes: 0 pass, 1 any FAIL, 2 server unreachable.
"""

import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_URL = "http://127.0.0.1:8188"
SCRIPT_DIR = Path(__file__).resolve().parent

# Inputs the editor sends as required and the output types it reads.
# "optional" lists inputs the editor also sends but tolerates when absent.
NODE_SPECS = [
    {
        "name": "UNETLoader",
        "required": ["unet_name", "weight_dtype"],
        "outputs": ["MODEL"],
    },
    {
        "name": "CLIPLoader",
        "required": ["clip_name", "type"],
        "optional": ["device"],
        "outputs": ["CLIP"],
    },
    {
        "name": "VAELoader",
        "required": ["vae_name"],
        "outputs": ["VAE"],
    },
    {
        "name": "TextEncodeQwenImage21",
        "required": ["clip", "prompt", "negative_prompt", "resolution", "images"],
        "optional": ["vae"],
        "outputs": ["CONDITIONING", "CONDITIONING", "LATENT"],
        "output_names": ["positive", "negative", "latent"],
    },
    {
        "name": "QwenImage21Cache",
        "required": ["model", "device", "dtype"],
        "outputs": ["MODEL"],
    },
    {
        "name": "KSampler",
        "required": [
            "model", "seed", "steps", "cfg", "sampler_name", "scheduler",
            "positive", "negative", "latent_image", "denoise",
        ],
        "outputs": ["LATENT"],
    },
    {
        "name": "SamplerCustomAdvanced",
        "required": ["noise", "guider", "sampler", "sigmas", "latent_image"],
        "outputs": ["LATENT", "LATENT"],
        "output_names": ["output", "denoised_output"],
    },
    {
        "name": "LoadImageMask",
        "required": ["image", "channel"],
        "outputs": ["MASK"],
    },
    {
        "name": "SetLatentNoiseMask",
        "required": ["samples", "mask"],
        "outputs": ["LATENT"],
    },
    {
        "name": "SAM3_Detect",
        "required": ["model", "image", "threshold", "refine_iterations", "individual_masks"],
        "optional": ["conditioning", "bboxes", "positive_coords", "negative_coords"],
        "lenient": ["conditioning", "bboxes", "positive_coords", "negative_coords"],
        "outputs": ["MASK", "BOUNDING_BOX"],
        "note": "segmentation is driven by point prompts (positive_coords/negative_coords); those stay optional",
    },
    {
        "name": "LoadBackgroundRemovalModel",
        "required": ["bg_removal_name"],
        "outputs": ["BACKGROUND_REMOVAL"],
    },
    {
        "name": "RemoveBackground",
        "required": ["bg_removal_model", "image"],
        "outputs": ["MASK"],
    },
    {
        "name": "LcimEmptyQwenLatent",
        "required": ["width", "height", "batch_size"],
        "outputs": ["LATENT"],
    },
    {
        "name": "QwenImageDiffsynthControlnet",
        "required": ["model", "model_patch", "vae", "image", "strength"],
        "optional": ["mask", "start_percent", "end_percent"],
        "outputs": ["MODEL"],
    },
    # Supporting nodes used by workflow.json.
    {
        "name": "LoadImage",
        "required": ["image"],
        "outputs": ["IMAGE", "MASK"],
    },
    {
        "name": "VAEDecode",
        "required": ["samples", "vae"],
        "outputs": ["IMAGE"],
    },
    {
        "name": "VAEEncode",
        "required": ["pixels", "vae"],
        "outputs": ["LATENT"],
    },
    {
        "name": "SaveImage",
        "required": ["images", "filename_prefix"],
        "outputs": ["IMAGE"],
        "output_names": ["images"],
    },
    {
        "name": "CFGGuider",
        "required": ["model", "positive", "negative", "cfg"],
        "outputs": ["GUIDER"],
    },
]

MODE_SPECS = [
    {
        "id": "M",
        "label": "Manual/combine",
        "nodes": ["TextEncodeQwenImage21", "QwenImage21Cache", "KSampler", "VAEDecode", "SaveImage"],
        "any": [["LoadImage", "LoadImageOutput"]],
        "note": "image from LoadImage or a prepared image",
    },
    {
        "id": "D",
        "label": "Direct",
        "nodes": ["TextEncodeQwenImage21", "QwenImage21Cache", "KSampler", "VAEDecode", "SaveImage"],
        "any": [["LoadImage", "LoadImageOutput"]],
        "note": "no VLM wrapper",
    },
    {
        "id": "A",
        "label": "Auto",
        "nodes": ["TextEncodeQwenImage21", "QwenImage21Cache", "KSampler", "VAEDecode", "SaveImage"],
        "any": [["LoadImage", "LoadImageOutput"]],
        "note": "autotune runs server-side",
    },
    {
        "id": "T",
        "label": "Text-to-image",
        "nodes": ["LcimEmptyQwenLatent", "TextEncodeQwenImage21", "QwenImage21Cache", "KSampler",
                  "VAEDecode", "SaveImage"],
        "note": "LoadImage not required",
    },
    {
        "id": "mask",
        "label": "Mask inpaint",
        "nodes": ["LoadImageMask", "SetLatentNoiseMask", "VAEEncode"],
    },
    {
        "id": "outpaint",
        "label": "Outpaint",
        "nodes": ["VAEEncode", "SetLatentNoiseMask"],
    },
]


class FailFast(Exception):
    pass


class Report:
    def __init__(self, fail_fast=False):
        self.rows = []
        self.fail_fast = fail_fast

    def add(self, level, section, message, detail=""):
        self.rows.append({"level": level, "section": section, "message": message, "detail": detail})
        if level == "FAIL" and self.fail_fast:
            raise FailFast(message)

    def counts(self):
        counts = {"PASS": 0, "WARN": 0, "FAIL": 0}
        for row in self.rows:
            counts[row["level"]] += 1
        return counts


def fetch_object_info(url, timeout):
    endpoint = url.rstrip("/") + "/object_info"
    with urllib.request.urlopen(endpoint, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def is_link(value):
    return (isinstance(value, list) and len(value) == 2
            and isinstance(value[0], str) and isinstance(value[1], int)
            and not isinstance(value[1], bool))


def check_node(spec, info):
    name = spec["name"]
    entry = info.get(name)
    if entry is None:
        return "FAIL", name, "missing from /object_info"

    inputs = entry.get("input") or {}
    required = list((inputs.get("required") or {}).keys())
    optional = list((inputs.get("optional") or {}).keys())
    outputs = list(entry.get("output") or [])
    output_names = list(entry.get("output_name") or [])

    problems = []
    for key in spec["required"]:
        if key in required:
            continue
        if key in optional:
            problems.append(("WARN", "input '%s' is now optional" % key))
        else:
            problems.append(("FAIL", "missing required input '%s'" % key))
    for key in required:
        if key not in spec["required"]:
            problems.append(("WARN", "new required input '%s' not sent by the editor" % key))
    for key in spec.get("lenient", []):
        if key not in optional and key not in required:
            problems.append(("WARN", "optional input '%s' no longer advertised" % key))

    expected = spec["outputs"]
    if outputs[:len(expected)] != expected:
        problems.append(("FAIL", "output types %s, expected %s" % (outputs, expected)))
    elif len(outputs) != len(expected):
        problems.append(("WARN", "extra outputs %s" % outputs[len(expected):]))

    names = spec.get("output_names")
    if names and output_names[:len(names)] != names:
        problems.append(("WARN", "output names %s, expected %s" % (output_names, names)))

    if set(spec["required"]) == set(required) and spec["required"] != required:
        problems.append(("WARN", "required input order differs: %s" % required))

    level = "FAIL" if any(p[0] == "FAIL" for p in problems) else ("WARN" if problems else "PASS")
    detail = "required: %s | optional: %s | outputs: %s" % (
        ", ".join(required) or "-",
        ", ".join(optional) or "-",
        ", ".join("%d=%s" % (index, type_name) for index, type_name in enumerate(outputs)) or "-",
    )
    if spec.get("note"):
        detail += "\nnote: " + spec["note"]
    for severity, text in problems:
        detail += "\n%s: %s" % (severity, text)
    return level, name, detail


def check_workflow(workflow, info, offline):
    problems = []
    if not isinstance(workflow, dict):
        return [("FAIL", "workflow is not a node map")]
    for node_id, node in workflow.items():
        if not isinstance(node, dict):
            problems.append(("FAIL", "node %s is not an object" % node_id))
            continue
        class_type = node.get("class_type")
        if not class_type:
            problems.append(("FAIL", "node %s has no class_type" % node_id))
            continue
        if not offline and class_type not in info:
            problems.append(("FAIL", "node %s: class_type '%s' not in /object_info" % (node_id, class_type)))
        for input_name, value in (node.get("inputs") or {}).items():
            if not is_link(value):
                continue
            source, slot = value
            if source not in workflow:
                problems.append(("FAIL", "node %s.%s links to missing node %s" % (node_id, input_name, source)))
                continue
            source_class = (workflow[source] or {}).get("class_type")
            if offline or source_class not in info:
                continue
            output_count = len(info[source_class].get("output") or [])
            if slot < 0 or slot >= output_count:
                problems.append(("FAIL", "node %s.%s slot %d is invalid for %s (%d outputs)"
                                 % (node_id, input_name, slot, source_class, output_count)))
    return problems


def check_mode(spec, info):
    problems = []
    for name in spec["nodes"]:
        if name not in info:
            problems.append("missing " + name)
    for group in spec.get("any", []):
        present = [name for name in group if name in info]
        if not present:
            problems.append("missing one of " + "/".join(group))
    status = "FAIL" if problems else "PASS"
    detail = ", ".join(spec["nodes"])
    if spec.get("any"):
        detail += " (image: %s)" % "/".join(spec["any"][0])
    if spec.get("note"):
        detail += "\nnote: " + spec["note"]
    for problem in problems:
        detail += "\n" + problem
    return {"id": spec["id"], "label": spec["label"], "status": status,
            "nodes": spec["nodes"], "detail": detail}


def find_controlnet_source():
    bases = [SCRIPT_DIR] + list(SCRIPT_DIR.parents)
    for base in bases:
        candidates = [
            base / "ComfyUI_windows_portable" / "ComfyUI" / "comfy_extras" / "nodes_model_patch.py",
            base / "ComfyUI" / "comfy_extras" / "nodes_model_patch.py",
        ]
        for path in candidates:
            if path.is_file():
                return path
    return None


def probe_controlnet():
    source = find_controlnet_source()
    if source is None:
        return {
            "status": "UNKNOWN",
            "label": "UNKNOWN (file not found)",
            "source": None,
            "wan21": False,
            "dim_fix": False,
            "advice": "ComfyUI source not found; keep controlnet_ready: false until it can be inspected.",
        }

    text = source.read_text(encoding="utf-8", errors="replace")
    match = re.search(
        r"def process_input_latent_image\(self[^)]*\):(.*?)(?=\n    def |\nclass )",
        text, re.S,
    )
    body = match.group(1) if match else ""
    wan21 = "Wan21(" in body
    dim_fix = bool(re.search(r"unsqueeze\(", body))

    if wan21 and dim_fix:
        status = "POSSIBLY_FIXED"
        label = "POSSIBLY_FIXED (inspect manually)"
        advice = ("re-enable controlnet_ready and test with a real 512 px render before shipping.")
    elif wan21:
        status = "KNOWN_BROKEN"
        label = "KNOWN_BROKEN (upstream not fixed)"
        advice = ("keep controlnet_ready: false; Wan21 mean/std are 5D while process_input_latent_image "
                  "passes a 4D latent.")
    else:
        status = "POSSIBLY_FIXED"
        label = "POSSIBLY_FIXED (inspect manually)"
        advice = ("Wan21 scaling is no longer applied in process_input_latent_image; inspect manually, "
                  "then re-enable controlnet_ready and test with a real 512 px render.")
    return {
        "status": status,
        "label": label,
        "source": str(source),
        "wan21": wan21,
        "dim_fix": dim_fix,
        "advice": advice,
    }


def format_row(row):
    lines = ["[%s] %s" % (row["level"], row["message"])]
    for line in row["detail"].splitlines():
        lines.append("       " + line)
    return "\n".join(lines)


def print_text(report, mode_results, controlnet, workflow_path, info, args, result, counts):
    print("ComfyUI compatibility check")
    print("  url      : %s" % args.url)
    print("  workflow : %s" % workflow_path)
    if args.offline:
        print("  server   : skipped (offline mode)")
    elif info is not None:
        print("  server   : reachable, %d nodes" % len(info))

    for section, title in (("nodes", "Core node inputs/outputs"), ("workflow", "Workflow graph")):
        rows = [row for row in report.rows if row["section"] == section]
        if not rows:
            continue
        print("\n-- %s --" % title)
        for row in rows:
            print(format_row(row))

    if mode_results:
        print("\n-- Mode schemas --")
        width = max(len("%s %s" % (mode["id"], mode["label"])) for mode in mode_results)
        for mode in mode_results:
            label = ("%s %s" % (mode["id"], mode["label"])).ljust(width)
            print("  %s  %s" % (label, mode["status"]))
            for line in mode["detail"].splitlines():
                print("      " + line)

    if controlnet is not None:
        print("\n-- ControlNet regression probe --")
        print("  source: %s" % (controlnet["source"] or "not found"))
        print("  Wan21 in process_input_latent_image: %s" % ("yes" if controlnet["wan21"] else "no"))
        print("  dimension fix (unsqueeze): %s" % ("yes" if controlnet["dim_fix"] else "no"))
        print("  status: %s" % controlnet["label"])
        print("  advice: %s" % controlnet["advice"])

    print("\n-- Summary --")
    print("PASS %d  WARN %d  FAIL %d" % (counts["PASS"], counts["WARN"], counts["FAIL"]))
    print("RESULT: %s" % result)


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description="Early-warning compatibility test for the local mobile editor.",
    )
    parser.add_argument("--url", default=DEFAULT_URL, help="ComfyUI base URL (default: %(default)s)")
    parser.add_argument("--workflow", default=str(SCRIPT_DIR / "workflow.json"),
                        help="workflow JSON to validate (default: sibling workflow.json)")
    parser.add_argument("--timeout", type=float, default=30.0, help="request timeout in seconds")
    parser.add_argument("--json", action="store_true", dest="as_json", help="machine-readable output")
    parser.add_argument("--fail-fast", action="store_true", help="stop at the first FAIL")
    parser.add_argument("--offline", action="store_true",
                        help="skip server checks and run only the local/workflow parts")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    workflow_path = Path(args.workflow)
    report = Report(args.fail_fast)
    mode_results = []
    controlnet = None
    info = None

    if not args.offline:
        try:
            info = fetch_object_info(args.url, args.timeout)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            print("ComfyUI is not reachable at %s" % args.url)
            print("  %s/object_info: %s" % (args.url.rstrip("/"), exc))
            print("RESULT: OFFLINE")
            if args.as_json:
                print(json.dumps({
                    "url": args.url,
                    "server": {"reachable": False, "error": str(exc)},
                    "summary": {"pass": 0, "warn": 0, "fail": 0, "result": "OFFLINE"},
                }, indent=2))
            return 2

    try:
        workflow = json.loads(workflow_path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        report.add("FAIL", "workflow", "workflow not found: %s" % workflow_path)
        workflow = None
    except (OSError, ValueError) as exc:
        report.add("FAIL", "workflow", "cannot read %s: %s" % (workflow_path, exc))
        workflow = None

    try:
        if info is not None:
            for spec in NODE_SPECS:
                level, message, detail = check_node(spec, info)
                report.add(level, "nodes", message, detail)

        if workflow is not None:
            problems = check_workflow(workflow, info or {}, args.offline)
            for level, message in problems:
                report.add(level, "workflow", message)
            if not problems:
                report.add("PASS", "workflow", str(workflow_path),
                           "%d nodes, every link resolves" % len(workflow))

        if info is not None:
            for spec in MODE_SPECS:
                mode = check_mode(spec, info)
                mode_results.append(mode)
                report.add(mode["status"], "modes", mode["label"], mode["detail"])

        controlnet = probe_controlnet()
        level = {"KNOWN_BROKEN": "WARN", "UNKNOWN": "WARN"}.get(controlnet["status"], "PASS")
        report.add(level, "controlnet", controlnet["label"], controlnet["advice"])
    except FailFast:
        pass

    counts = report.counts()
    if counts["FAIL"]:
        result = "FAIL"
    elif args.offline:
        result = "OFFLINE"
    else:
        result = "PASS"
    exit_code = 1 if counts["FAIL"] else 0

    if args.as_json:
        print(json.dumps({
            "url": args.url,
            "offline": args.offline,
            "workflow": str(workflow_path),
            "server": {"reachable": info is not None,
                       "node_count": len(info) if info is not None else 0},
            "checks": report.rows,
            "modes": mode_results,
            "controlnet": controlnet,
            "summary": {"pass": counts["PASS"], "warn": counts["WARN"],
                        "fail": counts["FAIL"], "result": result},
        }, indent=2))
    else:
        print_text(report, mode_results, controlnet, workflow_path, info, args, result, counts)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
