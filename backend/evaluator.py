def evaluate_website(data: dict) -> list:
    issues = []

    if not data["title"]:
        issues.append({
            "category": "SEO",
            "severity": "high",
            "message": "Missing page title"
        })

    if not data["meta_description"]:
        issues.append({
            "category": "SEO",
            "severity": "medium",
            "message": "Missing meta description"
        })

    if data["h1_count"] == 0:
        issues.append({
            "category": "SEO",
            "severity": "medium",
            "message": "Missing H1 heading"
        })

    if data["h1_count"] > 1:
        issues.append({
            "category": "SEO",
            "severity": "low",
            "message": "Multiple H1 headings detected"
        })

    if data["images_without_alt"] > 0:
        issues.append({
            "category": "Accessibility",
            "severity": "medium",
            "message": f"{data['images_without_alt']} images without alt attribute"
        })

    return issues