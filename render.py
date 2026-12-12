"""Rebuild the v4.0 standalone reader from a full archive and Markdown sources."""
from pathlib import Path

if __name__=='__main__':
    if not (Path(__file__).resolve().parent/'lab/records/raw-seven.json').is_file():
        raise SystemExit('Use the full RosterShift-4.0.zip archive to rebuild the reader. See REPRODUCE.zh-CN.md.')
    from lab import render4
    print('Wrote results.html')
