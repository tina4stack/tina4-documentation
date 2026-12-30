# Task: Shapes - outside data checked and converted, in all four frameworks

**Outcome:** a developer declares what a request body, a config file or a model's reply should look like, the same way they declare a model, and gets back either clean data or every problem at once. It behaves the same in Python, PHP, Ruby and Node.js. An app that declares no shape runs exactly as it does today.

Origin: owner request 2026-12-30 - checking types on outside data, in all four frameworks, as an optional module.
Governing decisions: ADR-0004 (parity), ADR-0067 (no runtime dependencies). Builds on feature 19, `validation_contract.json`.
Feature 143. ADR: [ADR-0124](decisions/ADR-0124.md) (Proposed, for 3.13.175). Spec: [`specs/143-shapes.md`](specs/143-shapes.md). Fixture: [`fixtures/shapes_contract.json`](fixtures/shapes_contract.json), written before any code.

## Why
- Type hints don't check anything while a program runs. TypeScript's are gone by then, and Ruby has none, so hints can't be the shared source. A declared shape can.
- `Validator` checks but doesn't convert: after `integer("age")` passes, `age` may still be the text `"12"`. It also can't look inside nested objects or lists.
- Pydantic does this for Python only, at about 6 MB installed. All of tina4-python is 5.3 MB, and the core takes no dependencies.
- A trial for Python, standard library only, handled nested objects, lists, optional fields and "one of" in under 100 lines.

## How it looks
Declared with the fields each framework's models already use. A shape is a model with no table.

```python
class LineIn(Shape):
    product = StringField(required=True)
    quantity = IntegerField(required=True, min_value=1)

class OrderIn(Shape):
    customer = StringField(required=True, max_length=80)
    lines = ListField(LineIn, required=True)

@post("/api/orders")
@accepts(OrderIn)
async def create(request, response):
    return response(request.data.lines[0].quantity)   # a whole number, always
```

Outside a route: `OrderIn.read(data)` returns the clean data, or raises with every problem. PHP uses a `public array $fields = [...]` declaration, the form its ORM already takes (a PHP type can't carry `max_length`, a minimum or what a list holds), Ruby `integer_field :quantity`, Node `static fields`. A route takes its shape the way it already takes `noauth`/`secure`: `@accepts(OrderIn)` in Python, `->accepts(OrderIn::class)` in PHP, `.accepts(OrderIn)` in Ruby and Node, and `export const accepts = OrderIn` in a Node route file.

## Spec - acceptance criteria
**Optional**
- [ ] AC-1: given an app that declares no shape, when it's upgraded, then every request, response and error is byte for byte what it was
- [ ] AC-2: given a route with a shape beside one without, then only the first is checked - there's no global switch and no setting
- [ ] AC-3: given a route with a shape, then `request.body` still holds what was sent; the clean data is beside it

**Reading**
- [ ] AC-4: given good data, then every value comes back as its declared type, nested objects and lists included
- [ ] AC-5: given several things wrong, then all are reported at once, each with its place - `lines[0].quantity must be an integer`
- [ ] AC-6: given a field left out, then its default is used; with none and `required`, it's a problem; an optional field may be null
- [ ] AC-7: given a field the shape doesn't name, then it's left out of the clean data and isn't an error; a shape may ask for it to be refused
- [ ] AC-8: given the wrong kind of thing altogether - a list for an object, an empty body - then it's a problem reported, never a 500
- [ ] AC-9: given data nested past a fixed depth, then it's refused, so a hostile body can't exhaust the stack

**The same everywhere**
- [ ] AC-10: one conversion table in the contract fixture decides what counts as a whole number, a number, a yes/no, a date and text; all four give the same answer for every row
- [ ] AC-11: messages use the `Validator`'s existing words, so a client sees one language

**In a route**
- [ ] AC-12: given bad data, then the handler isn't called and the answer is the existing error envelope, `VALIDATION_FAILED`, 400, with the list of problems added
- [ ] AC-13: given a route with a shape, then Swagger shows that shape as the request body with nothing more written

## Non-goals
- No checking of ordinary function calls, and no type hints required anywhere
- No change to `Validator` or to the ORM's own validation
- No custom converters, computed fields or writing data out in the first version
- No new runtime dependency

## Found while planning
The four `Validator.integer` checks already disagree, on 5 of 13 values tried (run 2026-12-30 against each `v3` checkout):

| Value sent | Python | PHP | Ruby | Node |
|---|---|---|---|---|
| `1.5` | accepts | refuses | accepts | refuses |
| `true` | refuses | **accepts** | refuses | refuses |
| `"0x1A"` | refuses | refuses | accepts | accepts |
| `"1_000"` | accepts | refuses | accepts | refuses |
| `"1e3"` | refuses | refuses | refuses | accepts |

Shapes start from AC-10's table, so they agree from the first day. Aligning `Validator.integer` itself could refuse data an app accepts today, so it's a separate decision, not part of this work.

## Scope
- [x] ADR: shapes are declared, optional per route, and never read from type hints (ADR-0124, Proposed)
- [x] Spec `specs/143-shapes.md`, AC-1 to AC-13 each tied to fixture cases (gated by `audit-spec-coverage.py`)
- [x] Contract fixture `shapes_contract.json`, with the conversion table - before any code (6 invariants, 28 cases, all owed until four suites exist)
- [ ] Python, the reference: `Shape.read`, then the route, then Swagger (tina4-python#450 open, CI green at 6a44e303 with 0 skips: every fixture case green, AC-1 recorded on v3 and replayed byte for byte, 40/40 mutations killed)
- [ ] PHP, Ruby and Node.js, each against the same fixture
- [ ] `Validator.integer` aligned to the conversion table in all four, with a CHANGELOG Upgrading entry
- [ ] Docs: one page per framework, and the developer skills

## Parity
| | Python | PHP | Ruby | Node.js |
|---|---|---|---|---|
| Reading (AC-3 to AC-11) | ❌ | ❌ | ❌ | ❌ |
| Routes (AC-1, AC-2, AC-12) | ❌ | ❌ | ❌ | ❌ |
| Swagger (AC-13) | ❌ | ❌ | ❌ | ❌ |

## Tests (written first, real - no mocks, positive and negative)
- [ ] One per acceptance criterion in each framework, the route ones over a real server
- [ ] Every row of the conversion table, run from the fixture in all four
- [ ] AC-1: the existing suites pass untouched, and a recorded set of responses is identical before and after

## Bugs
- [ ] `Validator.integer` differs between the four - see above. Aligned to AC-10's table in all four in 3.13.175 (owner decision below), with a CHANGELOG Upgrading entry in each: refusing `1.5`, `true`, hex, underscores and exponents is the safe direction.

## Decisions (owner, 2026-12-30)
1. **Names:** `Shape`, `accepts` and `request.data`, in each language's casing. `data` is free on the request in all four today (checked against each `v3`), so AC-1 holds.
2. **A field the shape doesn't name:** left out quietly, as AC-7 has it, so an injected field such as `is_admin` never reaches the handler. A shape may opt in to refusing them.
3. **Whole numbers:** the conversion table is strict - a whole JSON number, or plain decimal digits with an optional sign; `1.5`, `true`, `"0x1A"`, `"1_000"` and `"1e3"` are refused. `Validator.integer` is aligned to the same table in all four in 3.13.175. Python is not the tiebreaker here: it accepts `1.5`, and copying it would copy a defect.
4. **PHP declares a shape with a `$fields` array,** as its ORM already allows, not typed properties.
5. **Order:** after 3.13.174 ships the security fixes; the ADR and the fixture first, Python as the reference, then PHP, Ruby and Node.js against the same fixture. `ListField` and the nested-shape field live in the shapes module, not the ORM (the non-goals keep the ORM unchanged).
6. **Yes/no takes `"on"`** as true, the text a ticked HTML checkbox with no value sends. `"off"`, `"yes"` and `"no"` stay refused (SHP-18, SHP-25).
7. **Empty text from a form is a field left out** on a whole-number, number or date field: its default or null, and "is required" when it's required (SHP-26, SHP-27). Shapes only: `Validator.integer` still refuses `""`.
8. **A pattern matches the whole text,** from the first character to the last, in a shape, in the `Validator`'s regex rule and in an ORM field's pattern, in all four (SHP-28). Measured before: Python matched from the start only (`re.match`), PHP, Ruby and Node anywhere. The Validator and ORM change ships first, on its own PRs (python#452, php#512, ruby#286, nodejs#330), with a CHANGELOG Upgrading entry: `.*abc.*` keeps a partial match.

## Commits
- docs `7b0ad31c`  plan: shapes - ADR-0124, spec 143 and the contract fixture (#287)
- python `4bad34f9`  request: read a JSON body too deep for the parser as malformed JSON (#450; found by SHP-15, a pre-existing drop/500 on every JSON route)
- python `5aef83df`  shapes: read outside data against a declared shape, on a route and in Swagger (#450)
- python `c3bab4b8`  validator: align integer to the shapes conversion table (#450)
- python `c83ed6cf`  tests: give each shapes route its own handler and cover @accepts below @post (#450; closed two mutation survivors)
- python `5521a571`  shapes: split the converters so the metrics gate passes (#450)
- python `6a44e303`  tests: run the conversion table straight through the converters (#450; CI green at this head, 0 failed, 0 skipped)

## Status: In Progress - fixture and Python reference up for review; PHP, Ruby and Node.js next
