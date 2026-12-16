import unittest

from bridge.astm_parser import (
    ETX,
    STX,
    compute_astm_checksum,
    parse_astm_records,
    verify_and_extract_frame,
)


def build_frame(seq: int, text: str) -> bytes:
    body = f"{seq}{text}".encode("utf-8") + bytes([ETX])
    cs = compute_astm_checksum(body).encode("ascii")
    return bytes([STX]) + body + cs + b"\r\n"


class TestAstmParser(unittest.TestCase):
    def test_valid_checksum_and_extraction(self):
        frame = build_frame(1, "R|1|^^^WBC|7.4|10^3/uL|4.0-11.0|N")
        valid, line = verify_and_extract_frame(frame)
        self.assertTrue(valid)
        self.assertEqual(line, "R|1|^^^WBC|7.4|10^3/uL|4.0-11.0|N")

    def test_corrupted_checksum_is_rejected(self):
        frame = build_frame(1, "R|1|^^^WBC|7.4|10^3/uL")
        corrupted = frame[:-4] + b"00\r\n"
        valid, _ = verify_and_extract_frame(corrupted)
        self.assertFalse(valid)

    def test_parse_report_records(self):
        lines = [
            "H|\\^&|||Analyzer^Model",
            "P|1||PAT-902",
            "O|1|SMP-441^01||^^^CBC",
            "R|1|^^^WBC|7.4|10^3/uL|4.0-11.0|N",
            "R|2|^^^HGB|14.2|g/dL|13.0-17.0|N",
        ]
        report = parse_astm_records(lines)
        self.assertEqual(report.patient_id, "PAT-902")
        self.assertEqual(report.sample_id, "SMP-441")
        self.assertEqual(len(report.observations), 2)
        self.assertEqual(report.observations[0].test_code, "WBC")
        self.assertEqual(report.observations[1].value, "14.2")


if __name__ == "__main__":
    unittest.main()
