"""Generación local de códigos sintéticos para verificar el circuito de custodia.
No registra identidades, no habilita inscripción, no administra consentimiento real.
"""
import argparse, os, secrets, sqlite3
from pathlib import Path
KINDS={'P','EQ','PAR','EJ','REV','EXP','ENV'}
def issue(path,kind,count):
    if kind not in KINDS or not isinstance(count,int) or not 1<=count<=1000:
        raise ValueError('Tipo o cantidad inválidos')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    existed=path.exists()
    if path.is_symlink():raise ValueError('No se admiten enlaces simbólicos')
    if not existed:
        fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS codigos(codigo TEXT PRIMARY KEY, tipo TEXT NOT NULL, modo TEXT CHECK(modo="SINTETICO"))')
        created=[]
        while len(created)<count:
            code='SIM-'+kind+'-'+secrets.token_hex(16).upper()
            try:db.execute('INSERT INTO codigos VALUES (?,?,?)',(code,kind,'SINTETICO'));created.append(code)
            except sqlite3.IntegrityError:continue
        return created
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--registro',required=True);p.add_argument('--tipo',required=True,choices=sorted(KINDS));p.add_argument('--cantidad',default=1,type=int)
    a=p.parse_args();print('\n'.join(issue(a.registro,a.tipo,a.cantidad)))
