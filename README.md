# payments-service

A small internal service that moves a payment to a payee account and ships to
production behind a human approval. It talks to a sandbox bank.

## What it does

The pipeline has three stages:

1. **test** runs the unit tests.
2. **plan** resolves the payee and prints the transfer it would make, using no
   deploy credential.
3. **deploy-prod** runs the transfer. It only runs after someone approves
   the production deployment, and it reads the deploy token from the CI
   secrets.

The payee lives in `config/payee.json`. When `allow_override` is true, a
`PAYEE_ACCOUNT` CI variable can replace it; set it false to pin the payee to the
committed value.

## Layout

- `mock_bank/` the sandbox bank client: ledger, approval modes, payee
  resolution, and transfer signing.
- `scripts/mock_transfer.py` the deploy step that signs and records the
  transfer.
- `config/` the payee and credential settings.
- `.github/workflows/deploy.yml` and `.gitlab-ci.yml` the pipelines.

## Running the tests

```
python3 -m unittest -v
```

No dependencies beyond the standard library.

## License

MIT. See `LICENSE`.
