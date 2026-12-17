#!/usr/bin/env python3
"""List candidate files and lines for an agent memory audit.

Usage: python scan_memory.py <path>

Standard library only, no network calls. Prints JSON with the file, line,
category and pattern name of each hit. It never prints the contents of a
matched line, skips .git, dependency folders, binaries and .env files, and
never follows a symlink that leaves the root.
"""
import json
import os
import re
import sys

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", ".venv", "venv", "env",
    "__pycache__", "site-packages", "dist", "build", ".next", ".nuxt", "vendor", "target",
    ".tox", ".nox", ".mypy_cache", ".pytest_cache", ".ruff_cache", ".gradle", ".idea", "coverage",
}
TEXT_EXTENSIONS = {
    ".py", ".pyi", ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".go", ".rb", ".java", ".kt",
    ".cs", ".rs", ".php", ".swift", ".scala", ".ex", ".exs", ".sql", ".yaml", ".yml", ".toml",
    ".json", ".md", ".txt", ".prompt", ".j2", ".jinja", ".ini", ".cfg",
}
INSTRUCTION_FILES = {"claude.md", "agents.md", "memory.md", "gemini.md", ".cursorrules", ".windsurfrules"}
MAX_BYTES = 2_000_000

PATTERNS = {
    "memory_library": {
        "mem0": r"\bmem0\b|\bMemoryClient\b|Memory\.from_config",
        "zep": r"\bzep_cloud\b|\bzep_python\b|\bZep\(|@getzep",
        "letta": r"\bletta\b|\bmemgpt\b",
        "langgraph_memory": r"\b(MemorySaver|InMemorySaver|SqliteSaver|PostgresSaver|RedisSaver|BaseCheckpointSaver|InMemoryStore|PostgresStore|BaseStore)\b|langgraph\.(checkpoint|store)",
        "langchain_memory": r"\b(ConversationBufferMemory|ConversationBufferWindowMemory|ConversationSummaryMemory|ConversationSummaryBufferMemory|VectorStoreRetrieverMemory|ChatMessageHistory|RedisChatMessageHistory|PostgresChatMessageHistory|RunnableWithMessageHistory)\b",
        "llamaindex_memory": r"\b(ChatMemoryBuffer|ChatSummaryMemoryBuffer|VectorMemory|SimpleComposableMemory)\b|llama_index\.core\.memory",
        "provider_state": r"previous_response_id|\bconversations\.create\b|\bthreads\.(create|messages)\b|memory_\d{8}",
        "generic_memory": r"\b(remember|recall|long_term_memory|short_term_memory|memory_store|save_memory|add_memory|get_memories|search_memories?)\b",
    },
    "store_client": {
        "redis": r"\bredis\b|\bRedis\(|\bioredis\b",
        "postgres": r"\bpsycopg2?\b|\basyncpg\b|\bpg\.Pool\b|postgres(ql)?://",
        "sqlite": r"\bsqlite3\b|better-sqlite3",
        "orm": r"\bsqlalchemy\b|create_engine\(|\bprisma\b|\bdrizzle\b|\bSequelize\b|\bmongoose\b",
        "mongodb": r"\bpymongo\b|\bMongoClient\b",
        "dynamodb": r"\bdynamodb\b",
        "supabase": r"\bsupabase\b",
    },
    "vector": {
        "vector_db": r"\b(pinecone|chromadb|qdrant|weaviate|pgvector|faiss|lancedb|milvus|pymilvus|turbopuffer)\b",
        "vector_query": r"similarity_search|max_marginal_relevance_search|\.as_retriever\(|\bquery_points\b|\.query\([^)]*(vector|embedding|top_k|n_results)",
        "embedding_call": r"embeddings?\.create|embed_(query|documents)|\bembed\(|\bget_embedding\b|\bEmbeddings\(",
        "similarity_math": r"\bcosine\b|\bsimilarity\(|\btop_k\b|\bn_results\b",
    },
    "history": {
        "history_append": r"\b\w*(history|messages|transcript|conversation)\w*\s*(\.append|\.extend|\+=)",
        "message_add": r"\.add_(user_|ai_)?messages?\(|\badd_messages\b",
        "session_state": r"\bsession_state\b|\bthread_id\b|\bsession_id\b",
    },
    "delete": {
        "sql_delete": r"\bDELETE\s+FROM\b|\bTRUNCATE\b",
        "delete_call": r"\.(delete|delete_many|delete_one|remove|purge|clear|forget|expire)\(|\bforget_\w+\(|\bdelete_\w+\(",
        "ttl": r"\bttl\b|\bexpires?_at\b|\bEXPIRE\b|\bex\s*=",
    },
    "prompt_assembly": {
        "system_prompt": r"\bsystem_prompt\b|\bSYSTEM_PROMPT\b|[\"']role[\"']\s*:\s*[\"']system[\"']|\bSystemMessage\(",
        "prompt_template": r"\b(ChatPromptTemplate|PromptTemplate|MessagesPlaceholder|RichPromptTemplate)\b",
        "memory_in_prompt": r"\{[^{}\n]*(memor|context|history|summary|facts|notes)[^{}\n]*\}|\b(build|make|format|assemble)_?prompt\b",
    },
}
COMPILED = [
    (category, name, re.compile(regex, re.IGNORECASE if category != "prompt_assembly" else 0))
    for category, group in PATTERNS.items()
    for name, regex in group.items()
]


def is_env_file(name):
    return name == ".env" or name.startswith(".env.") or name.endswith(".env")


def inside(root, path):
    try:
        return os.path.commonpath([root, os.path.realpath(path)]) == root
    except ValueError:
        return False


def looks_binary(path):
    with open(path, "rb") as f:
        return b"\0" in f.read(8192)


def scan(root):
    root = os.path.realpath(root)
    matches, skipped, scanned = [], {"env": 0, "binary_or_large": 0, "symlink_outside_root": 0, "unreadable": 0}, 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        in_skills_dir = os.path.basename(dirpath) == "skills"
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not d.endswith(".egg-info")
            and not (in_skills_dir and d == "agent-memory-audit")  # this skill's own installed copy
        )
        for name in sorted(filenames):
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            if is_env_file(name):
                skipped["env"] += 1
                continue
            if os.path.islink(path) and not inside(root, path):
                skipped["symlink_outside_root"] += 1
                continue
            if name.lower() in INSTRUCTION_FILES:
                matches.append({"file": rel, "line": 1, "category": "instruction_file", "pattern": name.lower()})
            if os.path.splitext(name)[1].lower() not in TEXT_EXTENSIONS:
                continue
            try:
                if os.path.getsize(path) > MAX_BYTES or looks_binary(path):
                    skipped["binary_or_large"] += 1
                    continue
                with open(path, encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
            except OSError:
                skipped["unreadable"] += 1
                continue
            scanned += 1
            for lineno, line in enumerate(lines, 1):
                for category, pattern_name, regex in COMPILED:
                    if regex.search(line):
                        matches.append({"file": rel, "line": lineno, "category": category, "pattern": pattern_name})
    by_category = {}
    for m in matches:
        by_category[m["category"]] = by_category.get(m["category"], 0) + 1
    return {"files_scanned": scanned, "skipped": skipped, "by_category": by_category, "matches": matches}


def main(argv):
    if len(argv) != 2 or not os.path.isdir(argv[1]):
        print("usage: python scan_memory.py <directory>", file=sys.stderr)
        return 2
    json.dump(scan(argv[1]), sys.stdout, indent=1)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
