# Phrasings that miss, and the ones that land

Tested with the local search over the docs these skills cite: a phrasing
lands when its page is in the top 3. When a query misses, try the right
column or run the hosted search with the original words.

| Misses | Lands |
|---|---|
| search as you type | autocomplete as you type |
| did you mean | spell correction suggestions |
| edge ngram | edge n-gram |
| hybrid search (lands on the LangChain pages) | filtered ann, reciprocal rank fusion |
| query the index instead of the table | querying an inverted index |
| search across multiple columns | to_tsquery field prefix multi field |
| boost a clause | a ^ factor boost |
| weight the title above the body | boost a field |
| call an LLM from SQL | generate text with a model |
| create embeddings in SQL | embedding model |
| index parquet files | index external data |
| read csv file | read_csv parameters |
| set password | ALTER ROLE |

Three more habits help:
- **Pasted errors** land best when they are pasted whole, without paraphrase.
- **Names beat descriptions.** When you know the function, statement or
  setting, use `describe_object` or `sdb_docs.object()` instead of search.
- **Broad topics** land on overview rows. Follow up with `list_docs` on the
  page and read the section you need.
