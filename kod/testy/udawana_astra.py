"""App-server Codeksa na niby: do prób słuchu i patrzenia. Bez sieci i bez aplikacji ChatGPT. Odpowiada w wielu wątkach naraz, jak prawdziwy.

Tekst pytania mówi, co ma zrobić: „0.3 cokolwiek” odpowiada po 0,3 s, „narzedzie” sięga po terminal, „prosba” prosi o zgodę, „padnij” kończy proces, „blad” kończy turę błędem,
„pusto” nie odpowiada nic. Wszystko, co przyszło, dopisuje do pliku obok, żeby próba mogła sprawdzić, o co poproszono."""
import json
import os
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path


def postaw() -> tuple[Path, Path]:
    """(program do podstawienia w astra.CODEX, plik z tym, co do niego przyszło)."""
    folder = Path(tempfile.mkdtemp(prefix="sowa-astra-"))
    serwer, przyszlo = folder / "codex", folder / "przyszlo.txt"
    serwer.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{Path(__file__).resolve()}" "{przyszlo}"\n')   # w ścieżce Pythona jest spacja, a „#!” jej nie przyjmuje
    serwer.chmod(serwer.stat().st_mode | stat.S_IXUSR)
    przyszlo.touch()
    return serwer, przyszlo


def przyszlo(plik: Path, metoda: str) -> list[dict]:
    return [m["params"] for m in map(json.loads, plik.read_text().splitlines()) if m["method"] == metoda]


def serwer(plik: str):
    zamek, watkow, przerwane = threading.Lock(), 0, set()

    def pisz(m):
        with zamek:
            print(json.dumps(m), flush=True)

    def tura(watek: str, nr: str, tekst: str):
        co, _, _ = tekst.partition(" ")
        zdarz = lambda metoda, **d: pisz({"method": metoda, "params": {"threadId": watek, "turnId": nr} | d})  # noqa: E731
        if co == "narzedzie":
            return zdarz("item/started", item={"type": "commandExecution", "command": "cat /etc/passwd"})
        if co == "prosba":
            return pisz({"id": 900, "method": "item/commandExecution/requestApproval", "params": {"threadId": watek}})
        if co == "padnij":
            os._exit(1)
        if co == "blad":
            return zdarz("turn/completed", turn={"id": nr, "status": "failed", "error": {"message": "limit wyczerpany"}})
        zdarz("item/started", item={"type": "reasoning"})
        koniec = time.time() + (float(co) if co.replace(".", "").isdigit() else 0)
        while time.time() < koniec:
            if nr in przerwane:
                return zdarz("turn/completed", turn={"id": nr, "status": "interrupted"})
            time.sleep(0.01)
        if co != "pusto":
            zdarz("item/completed", item={"type": "agentMessage", "text": f"odpowiedź na: {tekst}"})
        zdarz("turn/completed", turn={"id": nr, "status": "completed"})

    for l in sys.stdin:
        m = json.loads(l)
        with open(plik, "a") as f:
            f.write(json.dumps({"method": m["method"], "params": m.get("params") or {}}) + "\n")
        if m["method"] == "initialized":
            continue
        d, w = m.get("params") or {}, {}
        if m["method"] == "thread/start":
            watkow += 1
            w = {"thread": {"id": f"w{watkow}"}, "instructionSources": []} | ({"isolatedDynamicTools": d.get("isolatedDynamicTools")} if not Path(plik).with_name("nieodcieta").exists() else {})     # po aktualizacji ChatGPT to pole mogłoby zniknąć
        elif m["method"] == "turn/start":
            w = {"turn": {"id": f"t{m['id']}"}}
        elif m["method"] == "turn/interrupt":
            przerwane.add(d["turnId"])
        elif m["method"] == "account/rateLimits/read":
            w = {"rateLimits": {"primary": {"usedPercent": 12, "windowDurationMins": 300}, "secondary": {"usedPercent": 83, "windowDurationMins": 10080}, "rateLimitReachedType": None}}
        pisz({"id": m["id"], "result": w})
        if m["method"] == "turn/start":
            threading.Thread(target=tura, args=(d["threadId"], w["turn"]["id"], next(x["text"] for x in d["input"] if x["type"] == "text")), daemon=True).start()


if __name__ == "__main__":
    serwer(sys.argv[1])
