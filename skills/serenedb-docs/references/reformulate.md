# Phrasings that miss, and the ones that land

Tested against the local search of 26.09. When a query misses, try the right
column or run the hosted search with the original words.

| Misses | Lands |
|---|---|
| rows not visible after insert | visibility refresh model |
| search as you type | autocomplete as you type |
| did you mean | spell correction suggestions |
| levenshtein | fuzzy search typo tolerance |
| edge ngram | edge n-gram |
| hybrid search | filtered ann, reciprocal rank fusion |
| query the index instead of the table | querying an inverted index |
| search across multiple columns | to_tsquery field prefix multi field |
| @@ operator | match operator |
| boost a clause | a ^ factor boost |
| index parquet files | index external data |
| attach postgres | CREATE SERVER, connect to postgresql database |
| read csv file | read_csv parameters |
| csv to parquet | write parquet file |
| s3 credentials | aws credentials, which credential should I use |
| list files in s3 bucket | glob function to find filenames |
| install serenedb | system requirements |
| mcp endpoint | model context protocol, api=mcp |
| grant select on table | GRANT |
| set password | ALTER ROLE |

Three more habits help:
- **Pasted errors** land best when they are pasted whole, without paraphrase.
- **Names beat descriptions.** When you know the function, statement or
  setting, use `describe_object` or `sdb_docs.object()` instead of search.
- **Broad topics** land on overview rows. Follow up with `list_docs` on the
  page and read the section you need.
