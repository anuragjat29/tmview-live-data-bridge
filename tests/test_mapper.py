from app.mapper import map_response, map_row

RAW = {"tradeMarks": [
    {"ST13": "CR500002002000163", "tmName": "NIKE", "tmOffice": "CR",
     "applicationNumber": "2002-000163", "tradeMarkStatus": "Registered",
     "niceClass": [9], "applicantName": ["NIKE INNOVATE C.V."],
     "applicationDate": "2002-01-10T12:00:00.000Z"},
    {"ST13": "BR500000811058913", "tmName": "NIKE", "tmOffice": "BR",
     "applicationNumber": "811058913", "tradeMarkStatus": "Registered",
     "applicantName": ["Nike Innovate C.V."], "applicationDate": "1983-01-05T12:00:00.000Z"},
], "page": 1, "totalPages": 533, "totalResults": 15989}


def test_row():
    r = map_row(RAW["tradeMarks"][0])
    assert r["application_date"] == "2002-01-10"
    assert r["nice_classes"] == [9]
    assert r["source_url"].endswith("/CR500002002000163")


def test_missing_nice_defaults_empty():
    assert map_row(RAW["tradeMarks"][1])["nice_classes"] == []


def test_response_shape():
    out = map_response("nike", 1, RAW, "1.2.3.4", "2026-12-02T00:00:00+00:00")
    assert out["total_results"] == 15989 and out["count"] == 2
    assert set(out) == {"query", "page", "total_results", "count", "results",
                        "egress_ip", "fetched_live_at"}
