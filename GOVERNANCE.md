# How decisions are made

broots is a young project with one maintainer, [n-kukushkin](https://github.com/n-kukushkin), who decides what is merged and released. This page says by which rules, and will change when more people carry the work.

## What gets accepted

| Contribution | Needs |
|---|---|
| Correction of a text, a link or an address | The source where we can see it |
| An archive or a source | The [source rules](CONTRIBUTING.md#archives-and-sources), checked by a second person who opened the link |
| A country guide | The [template](broots/guides/countries/TEMPLATE.md), and one search carried out with it from start to finish |
| A research method, a change of instructions | A trial: what the agent did before and after. Longer instructions cost every user money |
| A program | A real use, a test, no required package beyond Python itself |
| An integration with a service | Works without it, sends nothing without the person's yes, no keys in the repository |

Reasons to refuse: private data, invented or unchecked sources, a wrapper around something that another project does well, a dependence on one paid service, unclear rights.

A refusal comes with a reason. You may ask once more with new arguments, and you may always fork.

## How a change goes in

1. The checks of [CONTRIBUTING.md](CONTRIBUTING.md#code) must pass. You run them on your computer before you send; GitHub runs them again on Linux and Windows, and every week on macOS, with reading rights only and without secrets.
2. A program says how dangerous the change is. A dangerous one needs a review of exactly this commit by somebody who did not write it: [levels](docs/SECURITY_ARCHITECTURE.md#from-a-change-to-your-computer).
3. The maintainer, or a reviewer who knows the country or subject, reads the change. We hope to answer within a week; this is no promise.
4. Changes are merged as one commit with the name of the author. `main` always works.

Code from outside is read before it is run. Checks of outside changes have no secrets and may only read.

## Becoming a reviewer

Someone who has made several good contributions on a country, a language or a part of the program may be asked to review others there. They are listed in [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Paid services

The maintainer may offer a hosted broots for money. It will be a separate product with its own code. The version here stays complete: no account, no payment to us and no connection to our servers for anything it does. Nothing will be moved out of it to be sold. Contributions are taken under the same Apache 2.0 license for everyone, and that includes the maintainer: like anybody else, a hosted service may use them.
