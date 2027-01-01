# Proof-first: how to add an invariant

Every property aorte guarantees lives in `inv.toml`. Code is an implementation
detail of those properties; tests are the justified residue. The ladder:

| Tier | Mechanism in Blood | Example in aorte |
|---|---|---|
| T0 | construction/compiler theorem: `linear`, smart constructor, `needs`/`fails`, `@budget`, pure `needs`-free function | `@budget(max_heap_allocs: 0)` scan tests; `Resolved` private `std.Redacted<str>` |
| T1 | contracts: `ensures` / requires | `sanitize`, `roff_escape`, `cell`, `fence`, the completion reply builders and the shell quote helpers (INV-10, INV-11, INV-12, INV-13, INV-18); `lookup_long` compare bound, `build_row` precedence, `error_code` / `rich_render_color` code envelope, `resolve_call` / `resolve_call_args` declared-name selection, the completion reply shapes and the scanner FSM transition laws on `Scanner.next_phase` (INV-04, INV-08, INV-09, INV-15, INV-19, INV-20) |
| T2 | bounded/exhaustive: model-check, SMT, small-domain | scanner FSM bounded `verify.spec` proofs (behind the T1 contract); parity grids; the bounded exhaustive tests kept as belt-and-braces behind the T1 contracts |
| T3 | unbounded/kernel proof | (none yet) |
| T4 | residue: fuzz, conformance corpus, external oracle | (none today: no T4 residue remains; see `PROOF_HOLES.md`) |

Rule 1: every invariant has one current tier and one target tier. The ratchet
allows only lowering (for example T4 to T0); a raised tier fails the gate.
Rule 2: every T4 entry needs a `justification`: why it cannot be T0-T3.
"We have not tried" is not a justification.
Rule 3: make it true by construction before proving it. One evaluator with two
modes beats proving two implementations agree.

## Add an invariant

1. Write the statement as a falsifiable property, not a description of code.
2. Choose the lowest tier that actually enforces it today. Read the code: a
   `@budget` or a `needs { }`/`fails { }` signature is T0, an exhaustive model
   check or bounded search is T2, a property/fuzz/fixture test is T4. Never
   claim a tier the mechanism does not implement.
3. Add or point at a test that fails if the property is broken. Name the
   mechanism as `path::test name`, and join several with ` | `.
4. Append an entry to `inv.toml`:

   ```toml
   [[inv]]
   id = "INV-22"
   statement = "The property, stated as a law."
   tier = "T0"            # current enforcement; T0-T4 only
   target = "T0"          # ratchet goal; must not be weaker than tier
   status = "enforced"    # stated | modeled | enforced | proven
   mechanism = "aorte/fast_tests.blood::the test name"
   gate = "G2"            # ARCHITECTURE.md section 12 gate
   justification = ""     # required when tier == "T4"
   ```

   Keep the next free `INV-nn` id; ids are never reused.
5. If the tier is T4, fill `justification` with the concrete reason no T0-T3
   mechanism exists (external oracle, unbounded input space, missing model),
   and add the escape to `PROOF_HOLES.md` with what would close it.
6. Update the expected count and the `walked` assertion in
   `aorte/inv_tests.blood`.
7. Run the gate:

   ```
   blood test aorte/inv_tests.blood
   ```

   The gate fails on an empty registry, a missing statement/tier/target/status/
   gate, a mechanism without `file::test`, a mechanism whose test or file does
   not exist, a duplicate id, a raised tier, or a T4 entry with no
   justification. It asserts the number of entries it walked.

8. Finish with the house gate: `blood check && blood lint`, and the relevant
   `blood test` pattern. Lint stays at 0 warnings.

## Changing a tier

- Lowering a tier (for example replacing a fixture test with a `@budget` or an
  exhaustive model check) is the normal ratchet move: update `tier` (and
  `target` when it becomes the new goal), and name the new mechanism.
- Raising a tier is a gate failure. If a mechanism regresses, fix the
  mechanism or record it in `PROOF_HOLES.md`; do not raise the tier silently.
- Removing an invariant requires deleting its entry and its mechanism test
  together, and explaining the change in the commit message.

## Where proofs live

- `aorte/*_tests.blood` - executable evidence referenced by `mechanism`.
- `aorte/scanner.blood` - the FSM model checked with `verify.spec`.
- `inv.toml` - the registry; `aorte/inv_tests.blood` - the registry gate.
- `PROOF_HOLES.md` - every escape that exists today and what would close it.
