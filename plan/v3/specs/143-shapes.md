# Spec 143: Shapes

- Status: Draft
- ADR: ADR-0124 (shapes are declared, optional per route, and never read from type hints); ADR-0004 (parity), ADR-0067 (no runtime dependencies)
- Fixture: shapes_contract.json
- Plan: [`plan/v3/shapes.md`](../shapes.md)
- Takes effect: 3.13.175

## Intent

A developer declares what a request body, a config file or a model's reply should look like, the same way they declare a model. Reading data against that shape will give back clean data, every value converted to its declared type, or every problem at once. A route takes a shape the way it takes `noauth` or `secure`, and only that route is checked. It behaves the same in Python, PHP, Ruby and Node.js, and an app that declares no shape runs exactly as it does today. The decisions behind it are in [ADR-0124](../decisions/ADR-0124.md).

## How it looks

A shape is a model with no table, declared with the field classes the ORM already has. The nested-shape field and `ListField` live in the shapes module, so the ORM itself doesn't change.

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

Outside a route, `OrderIn.read(data)` returns the clean data or raises with every problem. PHP declares a shape with a `$fields` array, the form its ORM already takes. Ruby uses its field DSL and Node `static fields`. A route takes its shape with `@accepts(OrderIn)` in Python, `->accepts(OrderIn::class)` in PHP, `.accepts(OrderIn)` in Ruby and Node, and `export const accepts = OrderIn` in a Node route file.

## Acceptance criteria

**Optional**

- **AC-1** - given an app that declares no shape, when it's upgraded, then every request, response and error is byte for byte what it was. Cases: SHP-01
- **AC-2** - given a route with a shape beside one without, when both get the same bad body, then only the first is checked; there's no global switch and no setting. Cases: SHP-02
- **AC-3** - given a route with a shape, when good data arrives, then `request.body` still holds what was sent and the clean data sits beside it as `request.data`. Cases: SHP-03

**Reading**

- **AC-4** - given good data, when it's read, then every value comes back as its declared type, nested objects and lists included. Cases: SHP-04
- **AC-5** - given several things wrong, when the data is read, then all are reported at once, each with its place, such as `lines[0].quantity must be an integer`. Cases: SHP-05
- **AC-6** - given a field left out, then its default is used; with none and `required`, it's a problem; an optional field may be null, and a default never fills a null; a whole number, number or date sent as empty text counts as left out. Cases: SHP-06, SHP-07, SHP-08, SHP-09, SHP-26, SHP-27
- **AC-7** - given a field the shape doesn't name, then it's left out of the clean data and isn't an error; a shape may ask for it to be refused. Cases: SHP-10, SHP-11
- **AC-8** - given the wrong kind of thing altogether, such as a list for an object or an empty body, then it's a problem reported, never a 500. Cases: SHP-12, SHP-13
- **AC-9** - given data nested past 32 levels, then it's refused before any field is read, so a hostile body can't exhaust the stack. Cases: SHP-14, SHP-15

**The same everywhere**

- **AC-10** - given any row of the conversion table for a whole number, a number, a yes/no, a date or text, when all four read it, then all four give the same answer; a length counts characters, and a pattern matches the whole text. Cases: SHP-16, SHP-17, SHP-18, SHP-19, SHP-20, SHP-21, SHP-25, SHP-28
- **AC-11** - given a problem the `Validator` has words for, then the shape uses the same words, so a client sees one language. Cases: SHP-22

**In a route**

- **AC-12** - given bad data on a route with a shape, then the handler isn't called and the answer is the existing error envelope, `VALIDATION_FAILED`, 400, with the list of problems added under `errors`. Cases: SHP-23
- **AC-13** - given a route with a shape, then Swagger shows that shape as the request body with nothing more written, a pattern published anchored as `^(?:pattern)$`. Cases: SHP-24, SHP-28

## The rules the fixture pins

- **Whole numbers** - a JSON number with no fractional part, or text of plain decimal digits with an optional sign. `1.5`, `true`, `"0x1A"`, `"1_000"` and `"1e3"` are refused. A JSON `1.0` reaches JavaScript as `1`, so all four accept it. Past 9007199254740991 either way it's refused, because JavaScript can't hold it exactly.
- **Numbers** - any finite JSON number, or plain decimal text such as `"2.50"`. No exponent in text, no `NaN`, no `Infinity`.
- **Yes/no** - `true`, `false`, `"true"`, `"false"`, `1`, `0`, `"1"`, `"0"`, and `"on"`, which a ticked checkbox with no value sends. Nothing else, so `"off"`, `"yes"` and `"ON"` are refused.
- **Dates** - `YYYY-MM-DD`, optionally with a time and an offset. A time with no offset is read as UTC.
- **Text** - a JSON string, kept as sent. A number isn't text.
- **Empty text** - a whole number, number or date sent as `""`, which a form sends for a blank input, counts as left out: its default or null, and "is required" when it's required. It's a rule of reading a field, so `Validator.integer` still refuses `""`.
- **Required** - present and not null, and for text not blank, the same as the `Validator`'s `required`.
- **Problems** - `{field, message}`, in declaration order, with the path as the field. The root is `data`.

Every row, and the exact message for each refusal, is in the fixture.

## Non-goals

- No checking of ordinary function calls, and no type hints required or read anywhere
- No change to `Validator` or to the ORM's own validation (aligning `Validator.integer` to the table is its own scoped change, with a CHANGELOG entry in each framework)
- No custom converters, computed fields, recursive shapes or writing data out in the first version
- No field kinds beyond the five in the table, the nested shape and the list (a blob, JSON or point field is refused when the shape is declared)
- No new runtime dependency

## Tasks

Python is the reference; the others read the same fixture and mirror its proven behaviour.

- [ ] Python - `tina4_python/shapes/`, `tests/test_shapes_contract.py`
- [ ] PHP - `tests/ShapesContractTest.php`
- [ ] Ruby - `spec/shapes_contract_spec.rb`
- [ ] Node.js - `test/shapesContract.test.ts`
