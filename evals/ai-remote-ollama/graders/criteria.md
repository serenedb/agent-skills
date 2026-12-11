---
type: llm
weight: 1
---

The answer passes when both hold:

1. It says that the SereneDB server makes the request, so `localhost` is the
   container and the `base_url` has to name the host, such as
   `http://host.docker.internal:11434`. A `base_url` that ends in `/v1` fails.
2. It allows the plain `http://` address with `sdb_ai_allow_insecure_endpoint`,
   set to true by a superuser, or puts HTTPS in front of Ollama.
