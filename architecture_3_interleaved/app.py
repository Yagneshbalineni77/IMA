"""
=============================================================================
IMA Generator — Flask Web Server
=============================================================================
Run with:  python app.py
Opens at:  http://localhost:5000
=============================================================================
"""

from flask import Flask, render_template, request, jsonify
import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from generator import intelligent_architecture_selector
from tradeoff_analyzer import generate_tradeoff_report
from tb_generator import generate_testbench
from sim_runner import run_simulation

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate_testbench", methods=["POST"])
def gen_testbench():
    try:
        result = request.get_json()
        filename, code = generate_testbench(result)
        return jsonify({"success": True, "filename": filename, "code": code})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/run_simulation", methods=["POST"])
def run_sim():
    try:
        data = request.get_json()
        result = data.get("result")
        tb_code = data.get("tb_code")
        tb_filename = data.get("tb_filename")
        if not result or not tb_code or not tb_filename:
            return jsonify({"success": False, "error": "Missing parameters"}), 400
            
        log = run_simulation(result, tb_code, tb_filename)
        return jsonify({"success": True, "log": log})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/generate", methods=["POST"])
def generate():
    try:
        data = request.get_json()
        config = {
            "memory_size":     int(data["memory_size"]),
            "data_width":      int(data["data_width"]),
            "num_ports":       int(data["num_ports"]),
            "read_ports":      int(data["read_ports"]),
            "write_ports":     int(data["write_ports"]),
            "priority":        data["priority"],
            "clock_frequency": int(data["clock_frequency"]),
            "access_pattern":  data["access_pattern"],
            "max_banks":       int(data["max_banks"]),
            "pipeline_depth":  int(data["pipeline_depth"]),
            "arbiter_type":    data["arbiter_type"],
        }

        result  = intelligent_architecture_selector(config)
        tradeoff = generate_tradeoff_report(config, result)

        peak_bw = result["num_banks"] * result["data_width"] * result["clock"] / 1e3

        import math
        clk = config["clock_frequency"]
        req_pipeline = 3 if clk >= 1500 else (2 if clk >= 1000 else (1 if clk >= 500 else 0))
        user_pipeline = config["pipeline_depth"]
        pipeline_overridden = result["pipeline_depth"] > user_pipeline

        return jsonify({
            "success":             True,
            "architecture":        result["architecture"],
            "data_width":          result["data_width"],
            "addr_width":          result["addr_width"],
            "num_banks":           result["num_banks"],
            "num_ports":           result["num_ports"],
            "arbiter_type":        result["arbiter_type"],
            "pipeline_depth":      result["pipeline_depth"],
            "peak_bw":             round(peak_bw, 1),
            "decision_log":        result["decision_log"],
            "tradeoff":            tradeoff,
            "pipeline_overridden": pipeline_overridden,
            "user_pipeline":       user_pipeline,
            "required_pipeline":   req_pipeline,
            "clock":               clk,
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


if __name__ == "__main__":
    print("\n  IMA Generator Web UI")
    print("  Open: http://localhost:8080\n")
    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)
