# Review performance and verification

The comparison baseline is the PR #7 merge, `f0a713c`. Local measurements used Apple silicon and Python 3.12.16. Each row is the median of five runs per revision in alternating order. Each run checked the output and compared a digest across revisions.

| Workload | Baseline median and range | Candidate median and range | Result |
| --- | ---: | ---: | --- |
| Audit 16,000 repeated paragraphs and one appended paragraph | 10.86 s (10.40–11.31 s) | 78.7 ms (78.0–78.9 ms) | 138× faster |
| Accept 18,000 changes in one batch, undo, and redo | 21.17 s (18.80–21.81 s) | 153 ms (149–154 ms) | 138× faster |
| Report 6,999 layout changes in a 7,000-paragraph Markdown document | 1.82 s (1.79–1.86 s) | 7.16 ms (6.84–8.07 ms) | 254× faster |
| Audit the bundled long example | 6.59 ms (6.58–6.77 ms) | 6.67 ms (6.61–6.71 ms) | No measurable difference |

The first path used to compare the repeated paragraphs with every occurrence in the other manuscript. A shared full prefix now provides the exact alignment opcodes. The old batch path spent 87% of its profiled time scanning the review for change IDs on the smaller profiling input. It now builds an index for each multi-item operation. The benchmark compares the complete decision snapshots and final text. The Markdown path now scans code fences once. It used to rescan the manuscript prefix for every difference. The batch timing starts after loading the documents and ends before any interface rendering or on-disk autosave. Audit timing excludes process launch and model inference. These are workload-specific gains. They do not establish a product-wide gain.

Run the comparison from the checkout you want to measure.

```sh
git worktree add --detach /tmp/acceptance-perf-baseline f0a713c
uv run --locked --python 3.12 python tools/benchmark_review_paths.py --base /tmp/acceptance-perf-baseline --case append --count 16000
uv run --locked --python 3.12 python tools/benchmark_review_paths.py --base /tmp/acceptance-perf-baseline --case batch --count 18000
uv run --locked --python 3.12 python tools/benchmark_review_paths.py --base /tmp/acceptance-perf-baseline --case example
uv run --locked --python 3.12 python tools/benchmark_review_paths.py --base /tmp/acceptance-perf-baseline --case layout --count 7000
```

Production source grew from 14,516 to 14,557 physical lines in this change. The count includes tracked Python, JavaScript, CSS, HTML, PyInstaller specs, and installer scripts, and excludes tests, generated prose assets, CI scripts, and developer tools. The code reduction target is unmet.

```sh
git ls-files '*.py' '*.js' '*.css' '*.html' '*.spec' '*.iss' |
  awk '!/^tests\/|^workbench\/assets\/prose\/|^\.github\/|^tools\//' |
  xargs wc -l | tail -1
```

## Historical regressions

The public main history through `f0a713c` contains 39 commits, including an initial source snapshot. The GitHub issue list at inspection returned seven pull requests and no separate issues. Earlier fixes contained inside snapshots cannot be reconstructed from commit titles alone.

| Evidence available in the public repository | Coverage |
| --- | --- |
| PR #4 preserved Word textbox paragraphs and paragraph boundaries | `test_document_properties.py` generates nested textboxes, line breaks, and edit directions. |
| PR #4 covered numeric normalization, stale model responses, fragile imports, and exports | `test_history_properties.py` exercises these paths with generated values. |
| `b988905` and `0fd81c0` fixed standalone example language and example menu activation | The added example-menu property covers both sample lengths and default and explicit languages through the menu callback. |
| `1eafe4e` repaired Python 3.10 compatibility | CI imports and exercises lexicon loading on Python 3.10 and 3.12. |
| `1b553aa` synchronized Word import help and translations | A generated test checks that both translations preserve every placeholder for Word import errors, including the original filename. |
| `831e67f` restored the onboarding flow | A generated test covers the required action order and prevents the walkthrough from reopening by itself for returning users. |
| `c02b685` fixed localized sample coverage in wheel acceptance | Installed wheel CI loads both examples in every supported language. |
| `078fa5e` and `221598d` changed Windows installer acceptance and the public installer link | Windows CI still gates artifact upload on a native installation test. The current PR leaves the download links at the tested release. |

Platform-specific failures and initial-snapshot fixes were not exhaustively converted.

## Invariants and counterexample

The [verification skill](../skills/verify-review/SKILL.md) gives the alignment argument and records the checked bounds for production alignment, batch decisions, undo and redo, and asynchronous save confirmation. It also covers Markdown fence diagnostics with generated inputs. Scratch changes breaking each check caused it to fail.

The original autosave logic confused two requests to turn off local saving because they shared the same marker on disk. Start disabling saves and delay the disk response. Save again, then disable saves a second time. When the first response arrives, the original implementation can report that the second disable succeeded while the new save is still on disk. The repair ties each response to the request that started the read.

The local Python 3.12 suite passed 1,143 tests. Nine tests required unavailable optional model weights. The finite checks cover the stated input spaces. They do not establish that every invariant in the application has been identified or proved.
