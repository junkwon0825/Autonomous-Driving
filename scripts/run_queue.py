"""작업 목록을 순서대로 실행. 한 줄 = "command config [seed]". 실패해도 다음 작업을 계속한다.

python scripts/run_queue.py <queue.txt>   # 로그: results/logs/<command>_<config>_<seed>.log
실행 중에 queue 파일 끝에 줄을 추가하면 이어서 실행한다.
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    queue = Path(sys.argv[1])
    logs = ROOT / "results" / "logs"
    done = 0
    while True:
        lines = [l.split() for l in queue.read_text(encoding="utf-8").splitlines() if l.strip() and l[0] != "#"]
        if done >= len(lines):
            break
        command, config, *seed = lines[done]
        done += 1
        args = [sys.executable, str(ROOT / "scripts" / "run.py"), command, "--config", f"configs/phase2/{config}.yaml"]
        if seed:
            args += ["--seed", seed[0]]
        tag = f"{command}_{config}_{seed[0] if seed else 42}"
        start = time.time()
        with (logs / f"{tag}.log").open("w", encoding="utf-8") as log:
            code = subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        print(f"{time.strftime('%H:%M:%S')} {tag} exit={code} {time.time() - start:.0f}s", flush=True)
    print(f"{time.strftime('%H:%M:%S')} queue finished", flush=True)


if __name__ == "__main__":
    main()
