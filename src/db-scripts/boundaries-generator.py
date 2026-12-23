#!/usr/bin/env python3
"""script for generating boundaries for a given dataset using an analyser."""
import argparse
import csv
import re

import pyhfst


def main():
    """Main function to generate boundaries for a given dataset."""
    parser = argparse.ArgumentParser(description="Generate boundaries"
                                     "for a given dataset.")
    parser.add_argument("--lexemes", "-l", type=str, required=True,
                        help="Path to the input dataset file.")
    parser.add_argument("--boundary", "-b", type=str, required=True,
                        help="Path to the input boundary file.")
    parser.add_argument("--output", "-o", type=str, required=True,
                        help="Path to the output file where boundaries will be saved.")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Enable verbose output.")
    parser.add_argument("--analyser", "-a", type=str, required=True,
                        help="Analyser to find boundaries for the lexemes.")
    args = parser.parse_args()
    lexemes = set()
    if args.verbose:
        print(f"Reading lexemes from {args.lexemes}")
        print(f"Reading boundaries from {args.boundary}")
        print(f"Using analyser from {args.analyser}")
        print(f"Output will be saved to {args.output}")
    his = pyhfst.HfstInputStream(args.analyser) if args.analyser else None
    analyser = his.read() if his else None
    i = 0
    if args.verbose:
        print("Reading lexemes...")
    with open(args.lexemes, "r", encoding="utf-8") as lexemes_file:
        tsvreader = csv.DictReader(lexemes_file, delimiter="\t")
        for tsv_parts in tsvreader:
            i += 1
            if args.verbose:
                if i % 1000 == 0:
                    print(f"Processed {i} lexemes...")
            lexkey = f"{tsv_parts['lemma']}\t{tsv_parts['homonym']}"
            lexemes.add(lexkey)
    i = 0
    boundaries = []
    boundkeys = set()
    if args.verbose:
        print("Reading boundaries...")
    with open(args.boundary, "r", encoding="utf-8") as boundary_file:
        tsvreader = csv.DictReader(boundary_file, delimiter="\t")
        for tsv_parts in tsvreader:
            i += 1
            if args.verbose:
                if i % 1000 == 0:
                    print(f"Processed {i} boundaries...")
            lexkey = f"{tsv_parts["lemma"]}\t{tsv_parts["homonym"]}"
            if lexkey not in lexemes:
                print(f"Warning: Lexeme '{lexkey}' in boundary file not found in lexemes dataset.")
            boundkeys.add(lexkey)
            lexeme = {}
            lexeme["lemma"] = tsv_parts["lemma"]
            lexeme["homonym"] = tsv_parts["homonym"]
            lexeme["boundaries"] = tsv_parts["boundaries"]
            boundaries.append(lexeme)
    j = 0
    doables = set()
    if args.verbose:
        print("pre-checkup to find doable entries...")
    for lexkey in lexemes:
        j += 1
        if args.verbose:
            if j % 1000 == 0:
                print(f"checked {j} entries")
        if lexkey in boundkeys:
            if args.verbose:
                print(f"Lexeme '{lexkey}' already has boundaries, skipping...")
            continue
        lemma = lexkey.split("\t")[0]
        analyses = analyser.lookup(lemma)
        for analysis in analyses:
            if "BOUNDARY" in analysis[0]:
                doables.add(lexkey)
                break
    j = 0
    for lexkey in doables:
        j += 1
        print(f"completion: {j}/{len(doables)}")
        lexeme = {}
        lexeme["lemma"], lexeme["homonym"] = lexkey.split("\t")
        analyses = analyser.lookup(lexeme["lemma"]) if analyser else []
        hyps = 0
        if not analyses:
            print(f"Warning: No analyses found for lexeme '{lexeme}'.")
        all_blocked = True
        for i, analysis in enumerate(analyses):
            blocked = True
            if "BOUNDARY" in analysis[0]:
                hyps += 1
                word_ids = re.findall(r"\[WORD_ID=([^\]]+)\]",
                                      analysis[0])
                blacklisted_word_ids = {"es", "ti", "lainen", "läinen", "mainen",
                                        "mäinen", "uus-", "to", "impi", "isä",
                                        "isi", "di-", "mi", "ja", "utu", "lo",
                                        "nen"}
                for k, word_id in enumerate(word_ids):
                    if k > 0 and word_id not in blacklisted_word_ids:
                        blocked = False
                boundstring = "|".join(word_ids)
                if not blocked:
                    print(f"{i} Lemma: {lexeme["lemma"]}, "
                          f"Analysis: {boundstring}")
                else:
                    print(f"{i} Lemma: {lexeme["lemma"]}, "
                          f"Analysis: {boundstring} (blocked)")
            else:
                print(f"{i} Lemma: {lexeme["lemma"]}, "
                      "(no boundary found)")
            if not blocked:
                all_blocked = False
        if hyps == 0 or all_blocked:
            print("Found no boundary hypotheses and skipping")
            continue
        solution = input("Enter the boundaries for this lexeme "
                         f"in {range(len(analyses))} (enter = 0): ")
        if solution.strip() == "":
            solution = "0"
        if solution.isdigit() and int(solution) in range(len(analyses)):
            boundaryanals = analyses[int(solution)][0]
            word_ids = re.findall(r"\[WORD_ID=([^\]]+)\]", boundaryanals)
            if "PROPN" in lexeme["homonym"]:
                boundstring = "-".join(word_ids)
            else:
                boundstring = "{WB}".join(word_ids)
            boundstring = boundstring.replace("--", "-")
            boundstring = boundstring.replace("-{WB}", "{WB}")
            boundstring = boundstring.replace("{WB}-", "{WB}")
            print(f"selected {boundstring}")
            if "nen{WB}" in boundstring:
                suggestion = boundstring.replace("nen{WB}", "s{WB}")
                answer = input("Use " + suggestion + " instead? "
                               "(enter to take) ")
                if answer.strip() == "":
                    boundstring = suggestion
            extras = input("is " + boundstring + " ok? (enter to ok) ")
            if extras.strip() != "":
                boundstring = boundstring + "__XXX " + extras
            lexeme["boundaries"] = boundstring
            print(f"Adding {boundstring} for {lexeme["lemma"]} "
                  f"{lexeme["homonym"]}")
        elif solution == "q":
            print("skipping res anad writing")
            break
        else:
            print(f"Invalid input {solution}, skipping this lexeme.")
            continue
        boundaries.append(lexeme)
    with open(args.output, "w", encoding="utf-8") as output_file:
        tsvwriter = csv.DictWriter(output_file, fieldnames=["lemma", "homonym",
                                                            "boundaries"],
                                   delimiter="\t")
        tsvwriter.writeheader()
        for boundary in boundaries:
            tsvwriter.writerow(boundary)


if __name__ == "__main__":
    main()
