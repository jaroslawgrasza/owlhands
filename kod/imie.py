"""Jak się woła ten program. Od 26.12.2026 nazywa się Owlhands, a wcześniej nazywał się Sowa i na tamto słowo dalej się odzywa.
Rozpoznawanie mowy zapisuje nową nazwę różnie: „Owl hands”, „Oulhends”, „Olhands”. W każdym języku słyszy ją inaczej: po hiszpańsku „h” to „j” albo nic."""

from jezyk import wg

IMIE = wg(
    pl=r"(?:owl?|oul|aul|awl|ołl?|ałl?|ol)[\s-]?h[aeę]n[dt]?[sz]?",
    # „All hands” to zebranie, a „Al Han” człowiek, więc „all” tu nie ma, a „al” dopiero razem z „s” na końcu
    en=r"(?:(?:owe?l|oul|aul|awl|ohl|ol)[\s'’-]{0,2}h[ae]n[dt]?['’]?[sz]?|(?:al|aol)[\s'’-]?h[ae]nd?['’]?[sz]|owl[\s-]?ands)",
    es=r"(?:(?:owe?l|oul|aul|aúl|awl|jaul)[\s'’-]?[hj][ae]n[dt]?['’]?[sz]?|(?:al|ol)[\s'’-]?[hj][ae]n[dt]?['’]?[sz]|(?:owl|oul|aul)[\s-]?an[dt]?s)")
WOLACZ = wg(pl=rf"(?:sowa|sowo|sova|zowa|sowę|{IMIE})", en=rf"(?:sowa|sowo|sova|zowa|{IMIE})", es=rf"(?:sowa|sowo|sova|soba|zowa|{IMIE})")
