def _parse_pcap(self, filepath: Path, task_pcap_rules: dict = None) -> ParsedFile:
    """Extract PCAP summary using tshark with per-task configurable extraction.

    Args:
        filepath: Path to the PCAP file.
        task_pcap_rules: Optional dict from the rubric specifying which
                         tshark extractions to run. Example:
                         {
                           "protocol_hierarchy": true,
                           "tcp_conversations": true,
                           "dns_queries": true,
                           "http_requests": true,
                           "custom_extractions": [
                               {
                                   "name": "tcp_syn_flood",
                                   "display_filter": "tcp.flags.syn==1 && tcp.flags.ack==0",
                                   "fields": ["ip.src", "ip.dst", "tcp.dstport"],
                                   "max_rows": 50
                               }
                           ]
                         }
    """
    rules = task_pcap_rules or self._default_pcap_rules()
    summary_parts = []

    # Protocol hierarchy
    if rules.get("protocol_hierarchy", True):
        result = self._run_tshark(
            ["-r", str(filepath), "-q", "-z", "io,phs"], timeout=30
        )
        if result:
            summary_parts.append(f"=== PROTOCOL HIERARCHY ===\n{result}")

    # TCP conversations
    if rules.get("tcp_conversations", True):
        result = self._run_tshark(
            ["-r", str(filepath), "-q", "-z", "conv,tcp"], timeout=30
        )
        if result:
            summary_parts.append(f"=== TCP CONVERSATIONS ===\n{result[:3000]}")

    # DNS queries
    if rules.get("dns_queries", True):
        result = self._run_tshark(
            [
                "-r",
                str(filepath),
                "-Y",
                "dns.qr==0",
                "-T",
                "fields",
                "-e",
                "dns.qry.name",
            ],
            timeout=30,
        )
        if result:
            unique = list(set(result.strip().split("\n")))[:50]
            summary_parts.append(f"=== DNS QUERIES ===\n" + "\n".join(unique))

    # HTTP requests
    if rules.get("http_requests", True):
        result = self._run_tshark(
            [
                "-r",
                str(filepath),
                "-Y",
                "http.request",
                "-T",
                "fields",
                "-e",
                "http.request.method",
                "-e",
                "http.host",
                "-e",
                "http.request.uri",
            ],
            timeout=30,
        )
        if result:
            summary_parts.append(f"=== HTTP REQUESTS ===\n{result[:2000]}")

    # Custom extractions from rubric
    for extraction in rules.get("custom_extractions", []):
        name = extraction.get("name", "custom")
        filter_expr = extraction.get("display_filter", "")
        fields = extraction.get("fields", [])
        max_rows = extraction.get("max_rows", 100)

        cmd = ["-r", str(filepath)]
        if filter_expr:
            cmd.extend(["-Y", filter_expr])
        cmd.extend(["-T", "fields"])
        for field in fields:
            cmd.extend(["-e", field])
        cmd.extend(["-c", str(max_rows)])

        result = self._run_tshark(cmd, timeout=30)
        if result:
            header = " | ".join(fields)
            summary_parts.append(f"=== CUSTOM: {name} ===\n{header}\n{result[:3000]}")

    content = (
        "\n\n".join(summary_parts) if summary_parts else self._scapy_summary(filepath)
    )

    return ParsedFile(
        filename=filepath.name,
        relative_path=str(filepath),
        content_type="pcap_summary",
        content=content,
        metadata={"original_file": str(filepath)},
    )


def _run_tshark(self, args: list, timeout: int = 30) -> str:
    """Run tshark with the given arguments and return stdout."""
    try:
        result = subprocess.run(
            ["tshark"] + args, capture_output=True, text=True, timeout=timeout
        )
        return result.stdout
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""


def _default_pcap_rules(self) -> dict:
    return {
        "protocol_hierarchy": True,
        "tcp_conversations": True,
        "dns_queries": True,
        "http_requests": True,
        "custom_extractions": [],
    }
