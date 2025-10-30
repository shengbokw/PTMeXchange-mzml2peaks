#!/usr/bin/env python3
import argparse
import os
import pandas as pd
from pyteomics import mzml


def parse_usi(usi):
    parts = usi.split(":")
    if len(parts) < 5:
        return None, None, None
    dataset = parts[1]
    filename = parts[2]
    scan_number = parts[4]
    return dataset, filename, scan_number


def main(tsv_file, mzml_dir, output_file):
    df = pd.read_csv(tsv_file, sep="\t")
    df[["Dataset", "Filename", "Scan"]] = df["USI"].apply(lambda x: pd.Series(parse_usi(x)))

    all_spectra = []

    for mzml_file in df["Filename"].unique():
        mzml_path = os.path.join(mzml_dir, mzml_file)
        if not os.path.exists(mzml_path):
            print(f"⚠️ File not found: {mzml_path}")
            continue

        print(f"Processing {mzml_file}...")
        scan_targets = set(df.loc[df["Filename"] == mzml_file, "Scan"].astype(str))

        with mzml.read(mzml_path) as reader:
            for spectrum in reader:
                scan_id = spectrum.get("id", "")
                for scan in scan_targets:
                    if f"scan={scan}" in scan_id:
                        mzs = spectrum["m/z array"]
                        intensities = spectrum["intensity array"]
                        for m, i in zip(mzs, intensities):
                            all_spectra.append({
                                "Filename": mzml_file,
                                "Scan": scan,
                                "m/z": m,
                                "Intensity": i
                            })

    out_df = pd.DataFrame(all_spectra)
    out_df.to_csv(output_file, index=False)
    print(f"✅ Exported {len(out_df)} peaks to {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert USI TSV + mzML files into an MGF file")
    parser.add_argument("--tsv", required=True, help="TSV file containing USI column")
    parser.add_argument("--mzml_dir", required=True, help="Folder containing mzML files")
    parser.add_argument("--output", required=True, help="Output peak list file")
    args = parser.parse_args()

    main(args.tsv, args.mzml_dir, args.output)