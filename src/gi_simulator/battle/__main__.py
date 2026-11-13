"""Run with python -m gi_simulator.battle request.json --output result.json --csv hits.csv."""
import argparse
import json
from pathlib import Path
from .models import BattleRequest
from .runtime import simulate_battle, validate_battle


def main(argv=None):
    parser=argparse.ArgumentParser(description='Execute a user-authored battle rotation at 60 fps.')
    parser.add_argument('request',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--csv',type=Path)
    parser.add_argument('--seed',type=int)
    parser.add_argument('--no-log',action='store_true')
    parser.add_argument('--validate-only',action='store_true')
    args=parser.parse_args(argv)
    try:
        request=BattleRequest.model_validate_json(args.request.read_text(encoding='utf-8-sig'))
        if args.seed is not None:request.seed=args.seed
        if args.no_log:request.detailed_log=False
        if args.validate_only:
            errors=validate_battle(request)
            print(json.dumps({'valid':not errors,'errors':errors},ensure_ascii=False))
            return 1 if errors else 0
        result=simulate_battle(request)
        data=result.model_dump(mode='json')
        output=json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)
        if args.output:args.output.write_text(output+'\n',encoding='utf-8')
        else:print(output)
        if args.csv:args.csv.write_text(result.to_csv(),encoding='utf-8-sig')
        return 0 if result.completed else 1
    except (ValueError,KeyError,TypeError,OSError) as error:
        print(json.dumps({'completed':False,'error':str(error)},ensure_ascii=False))
        return 2


if __name__=='__main__':raise SystemExit(main())
