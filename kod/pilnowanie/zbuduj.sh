#!/bin/sh
# Buduje pomocnika dyżuru i zapisuje, z jakiego źródła powstał: próba i wgranie sprawdzają, czy nie jest starszy od main.swift.
set -e
cd "$(dirname "$0")"
swiftc -O -suppress-warnings -o ../pilnuje main.swift ../notch/jezyk.swift
shasum -a 256 main.swift | cut -d' ' -f1 > zbudowane
