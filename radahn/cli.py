"""Linha de comando (sem Streamlit): ingestão/análise em segundo plano, manutenção, demo.

  python -m radahn seed-demo | collect | analyze | authorize MAC | purge | dashboard
"""
from __future__ import annotations

import argparse
import subprocess
import sys

from .container import build_container
from .formatting import fmt_bytes
from .domain.models import Severity
from .settings import BASE_DIR


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="radahn", description="Radahn — monitor defensivo de rede doméstica")
    sub = p.add_subparsers(dest="cmd", required=True)
    sd = sub.add_parser("seed-demo", help="recria o banco com histórico simulado")
    sd.add_argument("--days", type=int, default=8)
    sd.add_argument("--seed", type=int, default=42)
    co = sub.add_parser("collect", help="avança a simulação (ingestão em segundo plano)")
    co.add_argument("--intervals", type=int, default=4)
    co.add_argument("--scenario", action="append", default=[])
    an = sub.add_parser("analyze", help="roda a detecção e imprime o resumo")
    an.add_argument("--window", type=int, default=24)
    au = sub.add_parser("authorize", help="marca um dispositivo como conhecido")
    au.add_argument("mac")
    pu = sub.add_parser("purge", help="remove tráfego mais antigo que a retenção")
    pu.add_argument("--days", type=int, default=None)
    sub.add_parser("dashboard", help="abre o dashboard Streamlit")
    args = p.parse_args(argv)

    if args.cmd == "dashboard":
        return subprocess.call([sys.executable, "-m", "streamlit", "run", "app.py"], cwd=str(BASE_DIR))  # lê .streamlit/config.toml

    c = build_container()
    if args.cmd == "seed-demo":
        c.demo.seed(args.days, args.seed)
        print("Banco populado com dados simulados.")
    elif args.cmd == "collect":
        c.demo.advance(args.intervals, args.scenario)
        print(f"{args.intervals} intervalo(s) ingeridos.")
    elif args.cmd == "authorize":
        c.device_service.authorize(args.mac)
    elif args.cmd == "purge":
        print(f"{c.maintenance.purge_old(args.days)} linhas removidas.")
    elif args.cmd == "analyze":
        r = c.detection.analyze(args.window)
        if r is None:
            print("Sem dados. Rode: python -m radahn seed-demo")
            return 1
        print(f"Janela {r.window_start} -> {r.window_end} | {r.elapsed_s:.2f}s")
        for d in r.devices.itertuples():
            print(f"  [{Severity(d.sev_rank).label:8}] {d.hostname:26} {d.status:15} "
                  f"env {fmt_bytes(d.bytes_sent):>9}  rec {fmt_bytes(d.bytes_recv):>9}")
        print(f"\nIncidentes ({len(r.incidents)}):")
        for i in r.incidents.itertuples():
            print(f"  [{Severity(i.sev_rank).label:8}] {i.inicio:%d/%m %H:%M} {i.dispositivo:26} {i.metric}")
    return 0
