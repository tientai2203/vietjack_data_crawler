import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Pipeline.Transform.vietjack_sft_common import run_subject_sft_cli


def main():
    run_subject_sft_cli(
        subject="lich_su",
        subject_label="Lịch sử",
        system_prompt="Bạn là trợ lý học tập môn Lịch sử. Hãy trả lời chính xác và giải thích ngắn gọn.",
        description="Build SFT JSONL from parsed VietJack history QA JSONL.",
    )


if __name__ == "__main__":
    main()
