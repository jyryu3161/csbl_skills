# Ponytail Clean Teaching Code Guide for Colab Notebooks

Inspired by the **Ponytail** anti-overengineering ruleset (`DietrichGebert/ponytail` — *"the best code is the code you never wrote"*), adapted specifically for university hands-on Colab notebooks.

## 1. The 7-Step Teaching Code Decision Ladder

Before adding any class, helper, or dependency to a Colab notebook cell, ask in order:

1. **Does this code help the student understand the concept?** If it only adds ceremony, delete it.
2. **Can we reuse a function already defined two cells earlier?** Prefer extending a simple function over rewriting a parallel class hierarchy.
3. **Does Python's standard library already do it?** Prefer `json`, `urllib.request`, `re`, `math`, `collections` over installing external packages unless the topic itself is that library.
4. **Can a plain `dict` or `list` replace a custom `@dataclass` / wrapper class?** In teaching notebooks, a 3-line `dict` is far easier to inspect and print than a 20-line custom record class.
5. **Is an installed dependency truly needed?** Keep `!pip install` optional or minimal.
6. **Can this step be shown in 5–15 readable lines?** Keep every code cell short enough to fit on one projector screen without scrolling.
7. **Only then write the minimum clean code that works** — while NEVER compromising input validation, clear error messages, or API key safety.

## 2. Teaching Code Anti-Patterns to Eliminate

| Avoid (Over-engineered AI Code) | Prefer (Ponytail Clean Teaching Code) |
|---|---|
| 60-line mock framework class with regex tokenizers & custom trace dataclasses | A 10-line plain function (`ask_stateless`, `ask_with_memory`) that prints the exact `messages` list sent |
| Deep inheritance trees (`Base -> Intermediate -> SafeWrapper`) | Small flat functions or a single minimal class matching the textbook |
| Swallowing exceptions silently or obscure one-liners | Clear 2-line guard clauses (`if not seq: raise ValueError(...)`) |
| Unnecessary type-gymnastics (`Callable[..., Tuple[Any, Optional[str]]]`) | Plain readable Python (`def multiply(a, b): return a * b`) |
| Week/course submission tables (`1주차 과제`, `AI 활용 기록`) | Pure topic exercises + short self-check `assert` lines |

## 3. Standard Colab Notebook Flow

1. **Topic Overview**: 3–4 bullet learning goals + 1-line runtime note (no week/course labels).
2. **Intuition Mini-Labs (Before the Main Code)**: 2–3 tiny 10-line experiments that make background fundamentals tangible (e.g., subword slicing, stateless vs stateful function calls, why `0.9 ** 5` drops fast).
3. **Textbook Core Implementation**: Faithful, minimal reproduction of the chapter's own code (`TinyAgent` etc.) exactly as taught.
4. **Concrete Step-by-Step Application**: Clean 15-line tool-calling + planning/reflection demo where students print the exact JSON intent, execution result, and updated plan.
5. **Optional Real API Cell**: Pure `urllib.request` call reading keys safely from Colab Secrets / `os.environ` (gracefully skips if no key).
6. **Short Practice Tasks (`TODO`) + Self-Check**: 2 concise exercises with immediate `assert` feedback and collapsible `<details>` solutions.
