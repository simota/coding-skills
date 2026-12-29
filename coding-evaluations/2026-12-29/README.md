# 2026-12-29 evaluation: rewritten skill bodies (rejected)

Decision: the rewrite (194603e) misses rule 3 of `PREREG.md` (overhead ratio 0.76, limit 0.75) and is reverted.
The trials ran `tree-A-to-B3.patch`; 194603e differs from it by one line of coding-ship/SKILL.md.

- A = 2bab4b0, C = no skills, B in `heldo`/`heldh` = tree B3, M = bodies reduced to links.
- `trials.jsonl`: every kept trial with its checks, score, tokens and final answer. `decision.txt`: the verdict.
- `heldo`/`heldh` decide; `dev*` were used while editing. `held*4` re-measures h9 on 194603e.
- Model identifiers are replaced by MODEL-MAIN / MODEL-MID / MODEL-SMALL, so hashes in `FREEZE.txt` do not match
  the files that named a model. Raw event streams and work trees (359 MB) are not kept.
- The held tasks are now seen: a new candidate needs new ones.

Recompute the verdict:

    python3 drivers/unpack.py trials.jsonl /tmp/runs && python3 drivers/decide.py /tmp/runs/heldo /tmp/runs/heldh

Repeat the trials (as root; `ns.sh` hides /home/user and /tmp from the run). TREE is a checkout holding skills/ etc.:

    cd drivers && python3 run.py --tasks held --cond A=TREE_A --cond B=TREE_B --cond C=none --reps 3 --out OUT --model MODEL
