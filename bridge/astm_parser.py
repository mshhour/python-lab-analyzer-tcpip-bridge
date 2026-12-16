"""ASTM E1381/E1394 frame verification and record parsing utilities."""

from __future__ import annotations

from dataclasses import dataclass, field

ENQ = 0x05
ACK = 0x06
NAK = 0x15
EOT = 0x04
STX = 0x02
ETX = 0x03
ETB = 0x17


@dataclass
class LabObservation:
    test_code: str
    value: str
    unit: str
    reference_range: str = ""
    flags: str = ""


@dataclass
class LabReport:
    sample_id: str = ""
    patient_id: str = ""
    observations: list[LabObservation] = field(default_factory=list)


def compute_astm_checksum(frame_body: bytes) -> str:
    """Compute ASTM 2-hex-digit checksum over bytes from frame number through ETX/ETB."""
    return f"{sum(frame_body) & 0xFF:02X}"


def verify_and_extract_frame(raw_frame: bytes) -> tuple[bool, str]:
    """Validate an ASTM <STX>...<ETX|ETB><CS><CR><LF> frame and strip frame number."""
    if len(raw_frame) < 6 or raw_frame[0] != STX:
        return False, ""

    end_idx = -1
    for marker in (ETX, ETB):
        idx = raw_frame.find(bytes([marker]))
        if idx != -1:
            end_idx = idx
            break

    if end_idx == -1 or end_idx + 3 > len(raw_frame):
        return False, ""

    body_for_cs = raw_frame[1 : end_idx + 1]
    provided_cs = raw_frame[end_idx + 1 : end_idx + 3].decode("ascii", errors="ignore").upper()
    if provided_cs != compute_astm_checksum(body_for_cs):
        return False, ""

    payload = raw_frame[1:end_idx].decode("utf-8", errors="replace")
    # Strip leading 1-digit ASTM frame sequence number (0-7)
    return True, payload[1:] if payload and payload[0].isdigit() else payload


def parse_astm_records(lines: list[str]) -> LabReport:
    """Parse stripped ASTM lines (P, O, R records) into a structured LabReport."""
    report = LabReport()
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        fields = line.split("|")
        rec_type = fields[0][:1]
        if rec_type == "P" and len(fields) > 3:
            report.patient_id = fields[3].strip() or fields[2].strip()
        elif rec_type == "O" and len(fields) > 2:
            report.sample_id = fields[2].strip().split("^")[0]
        elif rec_type == "R" and len(fields) > 4:
            raw_code = fields[2].strip()
            test_code = raw_code.split("^")[3] if raw_code.count("^") >= 3 else raw_code.replace("^", "")
            report.observations.append(
                LabObservation(
                    test_code=test_code,
                    value=fields[3].strip(),
                    unit=fields[4].strip(),
                    reference_range=fields[5].strip() if len(fields) > 5 else "",
                    flags=fields[6].strip() if len(fields) > 6 else "",
                )
            )
    return report
