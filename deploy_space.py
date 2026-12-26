"""Publish only public application files. Preserve the Space card and its SDK pin."""
from pathlib import Path
from huggingface_hub import HfApi, CommitOperationAdd

if __name__ == "__main__":
    files = [Path(f) for f in ("app.py", "rag_engine.py", "packages.txt")]
    files.extend(Path("src").rglob("*.py"))
    updates = [CommitOperationAdd(path_in_repo=str(f), path_or_fileobj=f.read_bytes()) for f in files]
    deps = [s for s in Path('requirements.txt').read_text().splitlines() if not s.startswith('streamlit')]
    updates.append(CommitOperationAdd(path_in_repo='requirements.txt', path_or_fileobj=('\n'.join(deps)+'\n').encode()))
    print(HfApi().create_commit(repo_id='abinish/RAG', repo_type='space', operations=updates,
                                commit_message='Publish tested RAG application'))
