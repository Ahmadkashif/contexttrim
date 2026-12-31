# Data sources

No text from these datasets is in this repo. `src/contexttrim/data/model.json` holds fitted trees and `results.json` holds scores. All files were fetched once, on 2026-12-31, by direct download.

## HotpotQA

- Source: https://hotpotqa.github.io/. The download host named there did not resolve, so the file came from the authors' Hugging Face copy: https://huggingface.co/datasets/hotpotqa/hotpot_qa, `distractor/train-00001-of-00002.parquet` (166 MB). Save as `data/hotpot/train1.parquet`.
- Authors: Zhilin Yang, Peng Qi, Saizheng Zhang, Yoshua Bengio, William W. Cohen, Ruslan Salakhutdinov, Christopher D. Manning, 2018
- Licence, quoted from https://hotpotqa.github.io/: "HotpotQA is distributed under a CC BY-SA 4.0 License"
- Used for fitting, choosing and testing.

## Qasper 0.3

- Source: https://huggingface.co/datasets/allenai/qasper, which links to `https://qasper-dataset.s3.us-west-2.amazonaws.com/qasper-train-dev-v0.3.tgz` (10.8 MB) and `qasper-test-and-evaluator-v0.3.tgz` (3.9 MB). Save as `data/qasper/dev.tgz` and `data/qasper/test.tgz`.
- Authors: Pradeep Dasigi, Kyle Lo, Iz Beltagy, Arman Cohan, Noah A. Smith, Matt Gardner, 2021
- Licence, quoted from the "Licensing Information" part of that page: "CC BY 4.0", https://creativecommons.org/licenses/by/4.0
- Used for fitting, choosing and testing.

## SQuAD 1.1, development file

- Source: https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json (4.9 MB). Save as `data/squad-dev.json`.
- Authors: Pranav Rajpurkar, Jian Zhang, Konstantin Lopyrev, Percy Liang, 2016
- Licence, quoted from https://rajpurkar.github.io/SQuAD-explorer/: "distributed under the CC BY-SA 4.0 license"
- Used for testing only.

## Changes made

Texts were cut into sentences, each sentence was turned into numbers, and the results were summed up into the scores shown.

## Made-up data

The lamp shop, its pages and every text in the demo, the examples and the tests are invented.
