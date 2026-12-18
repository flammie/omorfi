#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Check that every lemma gets analysed as a word id.
"""


import sys
from argparse import ArgumentParser, FileType
from sys import stderr

import pyhfst


def main():
    """Run the CLI."""
    a = ArgumentParser()
    a.add_argument("-L", "--lexemes", metavar="LEXFILE", type=open,
                   required=True, dest="lexfile",
                   help="read lexeme database from LEXFILE")
    a.add_argument("-a", "--analyser", metavar="ANALFILE", type=str,
                   required=True,
                   dest="analfilename", help="read analyser from ANALFILE")
    a.add_argument("-v", "--verbose", action="store_true", default=False,
                   help="Print verbosely while processing")
    options = a.parse_args()
    if options.verbose:
        print(f"opening analyser {options.analfilename}...")
    his = pyhfst.HfstInputStream(options.analfilename)
    analyser = his.read()
    fails = 0
    if options.verbose:
        print(f"reading lexemes from {options.lexfile.name}")
    for line in options.lexfile:
        lemma = line.split()[0]
        if options.verbose:
            print(f"looking up {lemma}")
        analyses = analyser.lookup(lemma)
        matched = False
        for analysis in analyses:
            if options.verbose:
                print(f"got {analysis[0]}")
            if f"WORD_ID={lemma}" in analysis[0]:
                matched = True
                break
        if not matched:
            print(f"no matches for {lemma}\nSeen:")
            for analysis in analyses:
                print(analysis[0])
            fails += 1
    if fails > 0:
        print(f"{fails} lemmas were failing plz to fixing "
              "(check lexemes.tsv, boundaries.tsv, continuations.tsv...)")
        sys.exit(1)


if __name__ == "__main__":
    main()
