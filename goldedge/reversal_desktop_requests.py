"""Prepare missing 2022–2023 desktop requests without opening directional outcomes."""
import argparse
from itertools import groupby
from pathlib import Path
from . import reversal_validation as v
from .historical_acquisition import RunLock

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local",type=Path,required=True)
    parser.add_argument("--confirm-authorized",action="store_true",required=True)
    args=parser.parse_args()
    local=args.local.resolve()
    root=local/"reversal-validation-2022-23"
    root.mkdir(parents=True,exist_ok=True)
    with RunLock(root/"run.lock"):
        rows=[r for r in v.schedule() if v.existing(local,root,r) is None]
        lines=[]
        for (symbol,day),group in groupby(rows,key=lambda r:(r["symbol"],r["date"])):
            hours=[r["hour_utc"] for r in group]
            start=prev=hours[0]
            for hour in hours[1:]:
                if hour!=prev+1:
                    lines.append(f"{symbol}\t{day}\t{start}\t{prev+1}")
                    start=hour
                prev=hour
            lines.append(f"{symbol}\t{day}\t{start}\t{prev+1}")
        path=root/"desktop-requests.tsv"
        tmp=path.with_suffix(".tmp")
        tmp.write_text("\n".join(lines)+("\n" if lines else ""),encoding="ascii")
        tmp.replace(path)
        print("Missing hours:",len(rows),"Desktop requests:",len(lines))
        print("Schedule:",path)

if __name__=="__main__":
    main()
