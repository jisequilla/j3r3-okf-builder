---
type: API
title: {{name}}
description: {{one_sentence_description}}
resource: {{openapi_or_proto_url}}
tags: [api, {{tags}}]
status: draft
owner: team:{{team}}
generated: { by: {{actor}}, at: {{now}} }
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Contract

{{What the API is for and who calls it, in one paragraph, above the line that names the canonical specification. Not its operations and fields: they are in the specification.}}

Canonical specification: `{{path_or_url}}`. This concept doesn't duplicate the contract; it summarizes semantics and usage.

# Main operations

{{One row per operation a caller uses, with its method and path and its use in a phrase. Not every endpoint and parameter: the specification holds them.}}

| Operation | Method / path | Use | Notes |
|---|---|---|---|

# Authentication and authorization

{{How a caller authenticates and which permission each operation needs, in one paragraph. Never a credential or a token itself.}}

# Examples

{{One short call per common use, in the code block, with its response when it helps. A placeholder such as $TOKEN stands for every credential.}}

```bash
curl -H "Authorization: Bearer $TOKEN" https://.../v1/...
```

# Exposed by

{{Links only, one per line: the system that serves the API.}}

* {{System: a link to /base/systems/<name>.md}}
