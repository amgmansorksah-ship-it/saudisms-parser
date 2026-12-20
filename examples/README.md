# Usage examples

Every SMS in this directory is synthetic. All names, values, timestamps, and card tails in the examples were invented. The two Alinma examples illustrate the [Arabic SAR purchase layouts checked in the local pilot](../docs/alinma-validation.md#validation-results).

With the package installed, run the Python demo or parse the same UTF-8 files using the CLI.

    python examples/smartbudget_preview.py
    saudisms --file examples/synthetic_purchase_en.txt --pretty
    saudisms --file examples/synthetic_purchase_ar.txt --pretty
    saudisms --sender Alinma --file examples/synthetic_alinma_online_ar.txt --pretty
    saudisms --sender Alinma --file examples/synthetic_alinma_pos_ar.txt --pretty
