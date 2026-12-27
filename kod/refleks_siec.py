"""Dwie sieci szybkiego oka i ich nauka. Działa w osobnym środowisku (torch, Core ML), a nie w Pythonie Owlhands.

Gotowa: RF-DETR Nano (Apache 2.0) zna 80 codziennych rzeczy (auto, człowiek, pies, telefon…) i widzi je w deszczu, w nocy i z odbiciami na jezdni.
Mikrosieć: 105 tysięcy wag, uczy się na miejscu z kilku klatek opisanych przez nauczyciela, w kilka sekund. Do wszystkiego, czego gotowa nie zna: postaci z gry, rury, pasek na stronie.
"""
import json
import shutil
import time
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as fn
from PIL import Image

GPU = "mps" if torch.backends.mps.is_available() else "cpu"
NAZWY = ("person|bicycle|car|motorcycle|airplane|bus|train|truck|boat|traffic light|fire hydrant|stop sign|parking meter|bench|bird|cat|dog|horse|sheep|cow|elephant|bear|zebra|giraffe|backpack|umbrella|handbag|tie|"
         "suitcase|frisbee|skis|snowboard|sports ball|kite|baseball bat|baseball glove|skateboard|surfboard|tennis racket|bottle|wine glass|cup|fork|knife|spoon|bowl|banana|apple|sandwich|orange|broccoli|carrot|hot dog|"
         "pizza|donut|cake|chair|couch|potted plant|bed|dining table|toilet|tv|laptop|mouse|remote|keyboard|cell phone|microwave|oven|toaster|sink|refrigerator|book|clock|vase|scissors|teddy bear|hair drier|toothbrush").split("|")
NUMERY = [n for n in range(1, 91) if n not in (12, 26, 29, 30, 45, 66, 68, 69, 71, 83)]     # numery klas w COCO mają dziury: pomyłka o jeden gubiła wszystkie ciężarówki
COCO = dict(zip(NAZWY, NUMERY))
SREDNIA, ODCHYLENIE = np.array([0.485, 0.456, 0.406], np.float32), np.array([0.229, 0.224, 0.225], np.float32)
WYCINEK = 320, 256                       # tyle widzi naraz mikrosieć podczas nauki


def z_coco(slowa: str) -> list[int]:
    """Numery klas gotowej sieci, gdy każde ze słów jest jedną z nich („car, truck, bus”), albo nic."""
    s = [w.strip().lower() for w in slowa.split(",") if w.strip()]
    return [COCO[w] for w in s] if s and all(w in COCO for w in s) else []


class Gotowa:
    """RF-DETR Nano w Core ML. Cały wycinek jest ściskany do kwadratu 384: na takim się uczyła i na innym kształcie jej wyniki słabną."""

    def __init__(self, plik: str, gdzie: str = "gpu"):
        import coremltools as ct
        self.m = ct.models.MLModel(plik, compute_units={"gpu": ct.ComputeUnit.CPU_AND_GPU, "ne": ct.ComputeUnit.CPU_AND_NE}[gdzie])
        self.we = self.m.get_spec().description.input[0]
        self.bok = self.we.type.multiArrayType.shape[-1]
        self.widz(np.zeros((64, 64, 3), np.uint8), [3])

    def widz(self, obraz: np.ndarray, klasy: list[int], prog: float = 0.15) -> np.ndarray:
        """obraz BGR; oddaje x0, y0, x1, y1, wynik, klasa"""
        h, w = obraz.shape[:2]
        x = (cv2.cvtColor(cv2.resize(obraz, (self.bok, self.bok)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255 - SREDNIA) / ODCHYLENIE
        o = list(self.m.predict({self.we.name: x.transpose(2, 0, 1)[None]}).values())
        ramki, wyniki = (o[0], o[1]) if o[0].shape[-1] == 4 else (o[1], o[0])
        p = 1 / (1 + np.exp(-wyniki[0][:, klasy].astype(np.float32)))
        i, k = np.where(p > prog)
        r = ramki[0][i]
        return np.c_[(r[:, 0] - r[:, 2] / 2) * w, (r[:, 1] - r[:, 3] / 2) * h, (r[:, 0] + r[:, 2] / 2) * w, (r[:, 1] + r[:, 3] / 2) * h, p[i, k], np.array(klasy)[k]].astype(np.float32) if len(i) else np.zeros((0, 6), np.float32)


class _Blok(nn.Module):
    def __init__(self, a, b, krok=1):
        super().__init__()
        self.s = nn.Sequential(nn.Conv2d(a, a, 5, krok, 2, groups=a, bias=False), nn.BatchNorm2d(a), nn.Conv2d(a, b, 1, bias=False), nn.BatchNorm2d(b), nn.ReLU(True),
                               nn.Conv2d(b, b, 3, 1, 1, groups=b, bias=False), nn.BatchNorm2d(b), nn.Conv2d(b, b, 1, bias=False), nn.BatchNorm2d(b))
        self.p = nn.Conv2d(a, b, 1, krok) if a != b or krok > 1 else nn.Identity()

    def forward(self, x):
        return fn.relu(self.s(x) + self.p(x), True)


class Mikro(nn.Module):
    """Mały U-Net: dla każdego piksela (w połowie rozdzielczości) mówi, która to rzecz. 0 to tło."""

    def __init__(self, ile: int, c: int = 16):
        super().__init__()
        self.ile = ile
        self.a = nn.Sequential(nn.Conv2d(3, c, 5, 2, 2), nn.BatchNorm2d(c), nn.ReLU(True))
        self.b, self.c, self.d, self.e = _Blok(c, 2 * c, 2), _Blok(2 * c, 4 * c, 2), _Blok(4 * c, 6 * c, 2), _Blok(6 * c, 6 * c, 2)
        self.d2, self.c2, self.b2, self.w = nn.Conv2d(12 * c, 4 * c, 1), _Blok(8 * c, 2 * c), _Blok(4 * c, 2 * c), nn.Conv2d(3 * c, ile + 1, 3, 1, 1)

    def forward(self, x):
        def do(q, w):
            return fn.interpolate(q, size=w.shape[2:], mode="bilinear", align_corners=False)
        a = self.a(x)
        b = self.b(a)
        c = self.c(b)
        d = self.d(c)
        d = fn.relu(self.d2(torch.cat([d, do(self.e(d), d)], 1)))
        c = self.c2(torch.cat([c, do(d, c)], 1))
        b = self.b2(torch.cat([b, do(c, b)], 1))
        return self.w(torch.cat([a, do(b, a)], 1))

    @torch.no_grad()
    def widz(self, obraz: np.ndarray) -> list[np.ndarray]:
        return ramki(self(torch.from_numpy(obraz).to(GPU).permute(2, 0, 1)[None].float().div(255)).softmax(1)[0].cpu().numpy())

    def zapisz(self, plik: str, wys: int, szer: int, boki: list | None = None, czego: dict | None = None):
        """Wersja dla Neural Engine, w plik.mlmodelc. Jedna klatka po drugiej: 3 ms, a przy 60 na sekundę ok. 5 ms, bo układ między klatkami zwalnia. Na GPU 9-15 ms, bo dzieli się z nauczycielem.
        Pierwsze wczytanie trwa ćwierć sekundy i dzieje się tutaj: szybkie oko, które wczytuje ją potem, ślepnie na 10 ms, a nie na 250. Przez tamte 250 ptak rozbijał się przy każdej nauce."""
        import coremltools as ct
        m = torch.export.export(_Pewnosci(self).cpu().eval(), (torch.zeros(1, 3, wys, szer),)).run_decompositions({})
        paczka = ct.convert(m, inputs=[ct.ImageType(name="x", shape=(1, 3, wys, szer), scale=1 / 255.0, color_layout=ct.colorlayout.BGR)], minimum_deployment_target=ct.target.macOS15,
                            compute_units=ct.ComputeUnit.CPU_AND_NE, compute_precision=ct.precision.FLOAT16, skip_model_load=True)
        paczka.save(plik + ".mlpackage")
        shutil.rmtree(plik + ".mlmodelc", ignore_errors=True)
        ct.models.utils.compile_model(plik + ".mlpackage", plik + ".mlmodelc")
        shutil.rmtree(plik + ".mlpackage", ignore_errors=True)
        Path(plik + ".mlmodelc", "rozmiar.json").write_text(json.dumps([wys, szer, boki or []]))
        Path(plik + ".mlmodelc", "nauka.json").write_text(json.dumps(czego or {}, ensure_ascii=False))
        Nauczona(plik)
        self.to(GPU)


def nauka(plik: str) -> dict:
    """Czego nauczyła się zapisana sieć: nazwy rzeczy po kolei, opisy, na których się uczyła, i te, które musiał zaznaczyć Claude."""
    try:
        return json.loads(Path(plik + ".mlmodelc", "nauka.json").read_text())
    except (OSError, ValueError):
        return {}


class _Pewnosci(nn.Module):
    def __init__(self, siec: nn.Module):
        super().__init__()
        self.siec = siec

    def forward(self, x):
        return self.siec(x).softmax(1)


class Nauczona:
    """Mikrosieć na Neural Engine."""

    def __init__(self, plik: str):
        import coremltools as ct
        self.m = ct.models.CompiledMLModel(plik + ".mlmodelc", ct.ComputeUnit.CPU_AND_NE)
        self.wys, self.szer, self.boki = json.loads(Path(plik + ".mlmodelc", "rozmiar.json").read_text())
        self.watpi = False                       # czy na ostatniej klatce było coś, co lepiej pokazać nauczycielowi
        self.widz(np.zeros((self.wys, self.szer, 3), np.uint8))

    def widz(self, obraz: np.ndarray) -> list[np.ndarray]:
        w = ramki(next(iter(self.m.predict({"x": Image.fromarray(cv2.cvtColor(obraz, cv2.COLOR_BGR2RGB))}).values()))[0])
        cale = [bez_skrawkow(r, b, self.szer, self.wys) for r, b in zip(w, self.boki or [(0, 0)] * len(w))]
        self.watpi = any(len(a) < len(b) for a, b in zip(cale, w)) or any((r[w_srodku(r, self.szer, self.wys), 4] < NIEPEWNE).any() for r in cale)
        return cale


def w_srodku(r: np.ndarray, szer: int, wys: int) -> np.ndarray:
    """Które ramki nie dotykają brzegu obrazu. Przy brzegu rzecz bywa ucięta, więc jej wielkość o niczym nie mówi."""
    return (r[:, 0] > 3) & (r[:, 1] > 3) & (r[:, 2] < szer - 3) & (r[:, 3] < wys - 3)


def bez_skrawkow(r: np.ndarray, bok: tuple, szer: int, wys: int) -> np.ndarray:
    """Bez kawałków, na jakie ta rzecz nigdy nie wyglądała. Ptak lecący dziobem w dół, w pozie, której sieć jeszcze nie widziała, miewał na sobie skrawek „rury”."""
    return r[~w_srodku(r, szer, wys) | (r[:, 2] - r[:, 0] >= bok[0]) & (r[:, 3] - r[:, 1] >= bok[1])]


def najmniejsze(klatki: list, ile: int) -> list:
    """Z opisanych klatek (kształt, ramki z numerem rzeczy): od jakiej szerokości i wysokości wierzyć każdej rzeczy."""
    boki = []
    for i in range(ile):
        w = [q for (wys, szer), r in klatki for q in r[r[:, 5] == i][w_srodku(r[r[:, 5] == i], szer, wys)]]
        boki.append([round(float(np.percentile([q[k + 2] - q[k] for q in w], 10)) * 0.5, 1) for k in (0, 1)] if len(w) >= 3 else [0, 0])
    return boki


NIEPEWNE = 0.75


def ramki(p: np.ndarray, najmniej: int = 24) -> list[np.ndarray]:
    """p: pewność każdego piksela (0 to tło), w połowie rozdzielczości. Dla każdej rzeczy ramki x0, y0, x1, y1, wynik. Rzeczy, które się stykają, są jedną."""
    kto, wynik = p.argmax(0), []
    for k in range(1, len(p)):
        ile, znaki, s, _ = cv2.connectedComponentsWithStats((kto == k).astype(np.uint8))
        suma = np.bincount(znaki.ravel(), p[k].ravel(), ile)
        wynik.append(np.array([(*(2 * v for v in brzegi(p[k], x, y, w, h)), suma[i] / a) for i, (x, y, w, h, a) in enumerate(s) if i and a >= najmniej / 4], np.float32).reshape(-1, 5))
    return wynik


def brzegi(p: np.ndarray, x: int, y: int, w: int, h: int) -> tuple:
    """Krawędzie z dokładnością do ułamka piksela: tam, gdzie pewność spada poniżej połowy. Bez tego prędkość małej rzeczy skacze o sto pikseli na sekundę."""
    H, W = p.shape
    x0, y0, x1, y1 = max(0, x - 1), max(0, y - 1), min(W, x + w + 1), min(H, y + h + 1)
    c = p[y0:y1, x0:x1]
    kol, wie = c.max(0), c.max(1)

    def brzeg(v, a, b):                    # a: pierwszy piksel poza rzeczą, b: pierwszy w środku
        return 0.5 if not 0 <= a < len(v) else 1 - float(np.clip((0.5 - v[a]) / max(v[b] - v[a], 1e-3), 0, 1))
    return (x - brzeg(kol, x - 1 - x0, x - x0) + 0.5, y - brzeg(wie, y - 1 - y0, y - y0) + 0.5, x + w + brzeg(kol, x + w - x0, x + w - 1 - x0) - 0.5, y + h + brzeg(wie, y + h - y0, y + h - 1 - y0) - 0.5)


NIE_WIEM = 255


def jak_tlo(obraz: np.ndarray, x0: int, y0: int, x1: int, y1: int, ile: int = 6, tol: int = 16) -> np.ndarray | None:
    """Które piksele w ramce wyglądają jak to, co jest tuż za nią w tym samym rzędzie. None, gdy rzecz zlewa się z tłem i po barwie nic nie widać.
    Ramka skały o zębatych brzegach ma w sobie trójkąty czarnego nieba: sieć nauczona, że to skała, widziała skały o 30 pikseli za szerokie."""
    w = obraz[y0:y1, x0:x1].astype(np.int16)
    tlo = np.zeros(w.shape[:2], bool)
    for a, b in ((x0 - ile, x0 - 1), (x1 + 1, x1 + ile)):
        if a >= 0 and b <= obraz.shape[1]:
            tlo |= np.abs(w - np.median(obraz[y0:y1, a:b], axis=1)[:, None]).max(2) <= tol
    return tlo if tlo.size and tlo.mean() < 0.6 else None


def maska(ksztalt: tuple, ramki: np.ndarray, pewne: float = 0.0, obraz: np.ndarray | None = None, zebate: list | tuple = ()) -> np.ndarray:
    """ramki: x0, y0, x1, y1, wynik, która rzecz (od 0). Większe pod spodem, żeby ptak przed rurą nie zniknął. Ramka z wynikiem poniżej pewne to nie tło i nie rzecz, tylko „nie wiadomo”:
    nauka omija to miejsce. Inaczej ta sama skała raz byłaby rzeczą, a raz tłem, zależnie od tego, czy nauczyciel akurat przekroczył próg."""
    m = np.zeros(ksztalt[:2], np.uint8)
    for r in sorted(ramki, key=lambda r: (r[4] >= pewne, -(r[2] - r[0]) * (r[3] - r[1]))):
        x0, y0, x1, y1 = (max(0, int(round(v))) for v in r[:4])
        m[y0:y1, x0:x1] = int(r[5]) + 1 if r[4] >= pewne else NIE_WIEM
        if int(r[5]) in zebate and r[4] >= pewne and x1 - x0 > 3 and y1 - y0 > 3 and (t := jak_tlo(obraz, x0, y0, min(x1, ksztalt[1]), min(y1, ksztalt[0]))) is not None:
            m[y0:y1, x0:x1][t] = NIE_WIEM
    return m


def ucz(obrazy: list, maski: list, ile: int, sekund: float, siec: Mikro | None = None, przerwij=lambda: False, los=None, odbijaj: bool = True) -> tuple[Mikro, float]:
    """Uczy na losowych wycinkach, powiększeniach, zmienionych barwach i odbiciach. Oddaje sieć i ostatni błąd.
    Odbicia są po to, że na początku gry rzeczy bywają tylko z jednej strony: bez nich oko nie wiedziało, co jest za skałą, i rozciągało ją na puste niebo."""
    los = los or np.random.default_rng()
    s = (siec or Mikro(ile)).to(GPU).train()
    opt = torch.optim.AdamW(s.parameters(), 4e-3, weight_decay=1e-3)
    x_, y_ = [torch.from_numpy(o).permute(2, 0, 1).float().div(255) for o in obrazy], [torch.from_numpy(m.astype(np.int64)) for m in maski]
    licz = np.bincount(np.concatenate([m[m != NIE_WIEM] for m in maski]), minlength=ile + 1) + 1.0
    wagi = torch.tensor(np.clip((licz.max() / licz) ** 0.5, 1, 12), dtype=torch.float32, device=GPU)      # ptak to pół procenta obrazu: bez wag sieć wolałaby go nie widzieć
    swieze, od, blad = np.linspace(0.5, 1.5, len(obrazy)), time.time(), 0.0                                # nowsze klatki częściej: gra zmienia wygląd
    while (t := (time.time() - od) / sekund) < 1 and not przerwij():
        for g in opt.param_groups:
            g["lr"] = 4e-3 * max(0.03, 1 - t)
        x, y = [], []
        for i in los.choice(len(obrazy), 8, p=swieze / swieze.sum()):
            h, w = x_[i].shape[1:]
            skala = los.uniform(0.8, 1.25)
            a, b = min(h, int(WYCINEK[0] / skala)), min(w, int(WYCINEK[1] / skala))
            gy, gx = los.integers(h - a + 1), los.integers(w - b + 1)
            q = fn.interpolate(x_[i][None, :, gy:gy + a, gx:gx + b], WYCINEK, mode="bilinear", align_corners=False)[0]
            c = fn.interpolate(y_[i][None, None, gy:gy + a, gx:gx + b].float(), (WYCINEK[0] // 2, WYCINEK[1] // 2), mode="nearest")[0, 0].long()
            if odbijaj and los.random() < 0.5:
                q, c = q.flip(-1), c.flip(-1)
            x.append(q * (1 + 0.2 * torch.randn(3, 1, 1)) + 0.1 * torch.randn(3, 1, 1))
            y.append(c)
        x, y = torch.stack(x).to(GPU), torch.stack(y).to(GPU)
        o = s(x)
        wiadomo = (y != NIE_WIEM)[:, None]
        p, y1 = o.softmax(1) * wiadomo, fn.one_hot(y.where(wiadomo[:, 0], 0), ile + 1).permute(0, 3, 1, 2).float() * wiadomo
        dice = 1 - (2 * (p * y1).sum((0, 2, 3)) + 1) / ((p + y1).sum((0, 2, 3)) + 1)
        strata = fn.cross_entropy(o, y, wagi, ignore_index=NIE_WIEM) + dice[1:].mean()
        opt.zero_grad()
        strata.backward()
        opt.step()
        blad = float(strata.detach())
    return s.eval(), blad
