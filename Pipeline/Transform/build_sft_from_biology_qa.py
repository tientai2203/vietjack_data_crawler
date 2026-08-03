import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Pipeline.Transform.vietjack_sft_common import run_subject_sft_cli


def main():
    run_subject_sft_cli(
        subject="sinh_hoc",
        subject_label="Sinh học",
        system_prompt="Bạn là trợ lý học tập môn Sinh học. Hãy trả lời chính xác và giải thích ngắn gọn.",
        description="Build SFT JSONL from parsed VietJack biology QA JSONL.",
    )


if __name__ == "__main__":
    main()
