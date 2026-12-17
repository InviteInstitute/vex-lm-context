# Privacy and reporting

Use fictional examples in public. Keep learner data and research files out of commits, issues, pull requests, screenshots, builds and logs.

## Keep the working files private

Store inputs and outputs outside the repository. A `.gitignore` rule cannot protect tracked files or text you paste into code.

| Artifact | What it may contain |
| --- | --- |
| Original or converted CSV | Identifiers, code, questions, model outputs and every other source field |
| Minified JSON | All original fields and values |
| Readable and evidence cells | Individual measurements, unusual combinations of events, source labels and run details |
| Pilot plan, replies and HTML | User text, code, measurements, prompts and answers |
| Measurements and reports | Information about a private collection or experiment |

Both views omit student, session and run IDs. Other details can still identify a learner.

## Network and file behavior

The converter, demo, measurement and review tools run locally. The optional token counter requires a local tokenizer file. Installation tools may need network access to obtain packages.

The pilot sends prompts only when you supply **both** a port and model. It connects to `127.0.0.1`. Before enabling it, check the service's permissions, logging, retention and forwarding behavior. If you are unsure, inspect the offline plan instead.

Never publish a review page. It escapes text and loads no scripts or remote files, but it still contains the original text.

The public page uses fictional examples. It has no uploads, third-party scripts, analytics or model connection.

Treat every CSV cell, label, program and reply as untrusted. The converter preserves existing spreadsheet formulas as text in the CSV. Import untrusted columns as text and never execute model output.

## Report privately

For a suspected leak or vulnerability, use [GitHub private vulnerability reporting](https://github.com/InviteInstitute/vex-lm-context/security/advisories/new). Include the affected command, revision and a minimal fictional reproduction. Omit real records, secrets and private links, even in a private report.

For a non-sensitive bug, use [the issue tracker](https://github.com/InviteInstitute/vex-lm-context/issues) with an invented example.
