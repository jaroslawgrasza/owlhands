"""Jak się woła ten program. Od 26.12.2026 nazywa się Owlhands, a wcześniej nazywał się Sowa i na tamto słowo dalej się odzywa.
Rozpoznawanie mowy zapisuje nową nazwę różnie: „Owl hands”, „Oulhends”, „Olhands”."""

IMIE = r"(?:owl?|oul|aul|awl|ołl?|ałl?|ol)[\s-]?h[aeę]n[dt]?[sz]?"
WOLACZ = rf"(?:sowa|sowo|sova|zowa|sowę|{IMIE})"
