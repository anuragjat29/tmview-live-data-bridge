
"""Map TMview's response rows to the shape the brief asks for."""

SOURCE_URL = "https://www.tmdn.org/tmdsview-cdc/trademark/data/{st13}"


def map_row(tm: dict) -> dict:
    st13 = tm.get("ST13", "")

    applicants = tm.get("applicantName") or []
    if isinstance(applicants, str):
        applicants = [applicants]

    nice_classes = tm.get("niceClass") or []
    if not isinstance(nice_classes, list):
        nice_classes = [nice_classes]

    application_date = tm.get("applicationDate")

    return {
        "name": tm.get("tmName"),
        "office": tm.get("tmOffice"),
        "status": tm.get("tradeMarkStatus"),
        "application_number": tm.get("applicationNumber"),
        "nice_classes": nice_classes,
        "applicant": "; ".join(str(a) for a in applicants),
        "application_date": str(application_date)[:10] if application_date else None,
        "st13": st13,
        "source_url": SOURCE_URL.format(st13=st13),
    }


def map_response(query: str, page: int, raw: dict, egress_ip: str, fetched_at: str) -> dict:
    rows = [map_row(t) for t in raw.get("tradeMarks", [])]

    return {
        "query": query,
        "page": page,
        "total_results": raw.get("totalResults", 0),
        "count": len(rows),
        "results": rows,
        "egress_ip": egress_ip,
        "fetched_live_at": fetched_at,
    }
