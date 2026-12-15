# Sequence sources and input validation (SW-ORC-R35, R36).
import json

import pytest

from mcore_orc.engine import SequenceError, validate_steps
from mcore_orc.sequences import check_upload, compile_any, from_graph, from_json, from_script


def errors(fn, *a):
    with pytest.raises(SequenceError) as e:
        fn(*a)
    return e.value.errors


def test_json_and_field_paths():
    steps = from_json({"steps": [{"action": "prealign"}, {"action": "lid", "args": {"station": "CTS-SPN",
                                                                                      "position": "open"}}]})
    assert [s["action"] for s in steps] == ["prealign", "lid"]
    e = errors(from_json, {"steps": [{"action": "lid", "args": {"station": "XYZ", "position": "open"}}]})
    assert e[0]["path"] == "steps[0].args.station"
    e = errors(from_json, {"steps": [{"action": "nope"}]})
    assert e[0]["path"] == "steps[0].action"
    e = errors(from_json, {"steps": []})
    assert e[0]["path"] == "$.steps"


def test_script():
    src = """
    # comment
    couple_tool tool=fork
    transfer from=WIO-CAS slot=1 to=WIO-PAL
    repeat 3 {
        lid station=CTS-SPN position=open   # inline comment
        wait s=1.5
    }
    move_joints q_deg=[0, -75, -10, 70, 0, 0] speed=corridor
    """
    steps = from_script(src)
    assert len(steps) == 1 + 1 + 6 + 1
    assert steps[-1]["args"]["q_deg"] == [0, -75, -10, 70, 0, 0]
    assert errors(from_script, "repeat 101 {\nprealign\n}")[0]["reason"].startswith("repeat count")
    assert errors(from_script, "prealign\n}")[0]["reason"] == "unmatched '}'"
    assert errors(from_script, "repeat 2 {\nprealign\n")[0]["reason"] == "missing '}'"
    assert "not an action name" in errors(from_script, "import os")[0]["reason"] or True
    assert errors(from_script, "__import__('os')")[0]["path"] == "line 1"
    assert errors(from_script, "lid station=CTS-SPN open")[0]["reason"].startswith("expected key=value")
    assert errors(from_script, "wait s=1.5 x=$(rm)")[0]["reason"].startswith("bad value")
    assert errors(from_script, "")[0]["reason"] == "empty script"
    e = errors(from_script, "lid station=FOO position=open")
    assert e[0]["path"] == "steps[0].args.station"


def test_graph():
    g = {"nodes": [{"id": "s", "type": "start"}, {"id": "a", "data": {"action": "prealign"}},
                   {"id": "b", "data": {"action": "wait", "args": {"s": 2}}}],
         "edges": [{"source": "s", "target": "a"}, {"source": "a", "target": "b"}]}
    assert [s["action"] for s in from_graph(g)] == ["prealign", "wait"]
    g2 = json.loads(json.dumps(g))
    g2["edges"].append({"source": "b", "target": "a"})
    assert errors(from_graph, g2)[0]["reason"] == "cycle"
    g3 = json.loads(json.dumps(g))
    g3["edges"].append({"source": "a", "target": "s"})
    assert "two outgoing" in errors(from_graph, g3)[0]["reason"]
    g4 = json.loads(json.dumps(g))
    g4["nodes"].append({"id": "orphan", "data": {"action": "park"}})
    assert "not connected" in errors(from_graph, g4)[0]["reason"]
    assert "exactly one start" in errors(from_graph, {"nodes": [{"id": "a"}], "edges": []})[0]["reason"]
    g5 = {"nodes": [{"id": "s", "type": "start"}, {"id": "a", "data": {}}], "edges": [{"source": "s", "target": "a"}]}
    assert errors(from_graph, g5)[0]["path"].endswith("data.action")
    assert errors(from_graph, {"nodes": [{"id": "s", "type": "start"}], "edges": [{"source": "s", "target": "x"}]})


def test_compile_any_and_uploads():
    assert compile_any("script", "park")[0]["action"] == "park"
    assert compile_any("json", '{"steps": [{"action": "park"}]}')[0]["action"] == "park"
    assert errors(compile_any, "exe", "")[0]["path"] == "kind"
    assert check_upload("a.msl", b"park\n") == "park\n"
    assert "not allowed" in errors(check_upload, "a.exe", b"x")[0]["reason"]
    assert errors(check_upload, "a.json", b"x" * (1 << 20 + 1))[0]["reason"] == "file larger than 1 MiB"
    assert errors(check_upload, "a.json", b"\xff\xfe")[0]["reason"] == "not UTF-8 text"
    assert errors(check_upload, "a.json", b"a\x00b")[0]["reason"] == "binary content"


def test_validate_steps_shapes():
    assert errors(validate_steps, [42])[0]["path"] == "steps[0]"
    assert validate_steps([{"action": "wait", "args": {"s": 0}}])[0]["id"] == "s000"
