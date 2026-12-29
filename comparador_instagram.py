# Compara las exportaciones JSON de seguidores y seguidos de Instagram, 
# generados por la exportacion del Accounts Center del mismo.

# Uso sin ARGS: selector de archivos (Tkinter). 
# Uso con ARGS: linea de comandos.

import argparse
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, unquote
from collections import Counter
from datetime import datetime, timezone
import sys

USER = re.compile(r'[a-z0-9._]{1,30}', re.ASCII)
PART = {
    'followers': re.compile(r'followers(?:_(\d+))?\.json', re.I),
    'following': re.compile(r'following(?:_(\d+))?\.json', re.I)
    }
LABELS = {
        'followers': 'seguidores', 
        'following': 'seguidos'
    }


def normalize(value):
    if not isinstance(value, str):
        raise ValueError('Nombre no textual')
    
    name = value.strip().removeprefix('@').lower()

    if not USER.fullmatch(name):
        raise ValueError(f'Nombre de usuario invalido: {value!r}')
    
    return name


def from_url(value):
    if not isinstance(value, str):
        raise ValueError('Enlace no textual')
    
    u = urlsplit(value.strip())
    parts = unquote(u.path).strip('/').split('/')

    if u.scheme not in ('https', 'http') or u.hostname not in ('instagram.com', 'www.instagram.com', 'm.instagram.com'):
        raise ValueError(f'Enlace externo a Instagram: {value!r}')
    
    if len(parts) == 2 and parts[0] == '_u':
        parts = parts[1:]
    
    if len(parts) != 1:
        raise ValueError(f'Ruta de perfil incorrecta o desconocida: {value!r}')
    
    return normalize(parts[0])

# Devuelve usuarios unicos encontrados y las estadísticas
# Nunca omite los registros invalidos (creo)
def read_role(paths, role, warnings):
    if not paths:
        raise ValueError(f'No se seleccionaron archivos de {LABELS[role]}')
    
    paths = [Path(p) for p in paths]
    
    if len({p.resolve() for p in paths}) != len(paths):
        raise ValueError('Se selecciono el mismo archivo mas de una vez')
    numbered = []
    plain = False
    users, duplicates, stats = {}, Counter(), []
    
    for path in paths:
        match = PART[role].fullmatch(path.name)
        opposite = 'following' if role == 'followers' else 'followers'
        
        if PART[opposite].fullmatch(path.name):
            raise ValueError(f'{path.name} esta seleccionado en la categoria equivocada')
        
        if match:
            if match[1] is None:
                plain = True
            else:
                numbered.append(int(match[1]))
        else:
            warnings.append(f'{path.name}: nombre no es estandar, verifica que la categoria este correcta')
        
        with path.open(encoding='utf-8-sig') as f:
            data = json.load(f)
        
        if isinstance(data, dict):
            key = 'relationships_' + role
            if key not in data or not isinstance(data[key], list):
                raise ValueError(f'{path.name}: no contiene una lista {key}')
            data = data[key]
        
        if not isinstance(data, list):
            raise ValueError(f'{path.name}: estructura JSON desconocida')
        
        entries = 0
        
        for i, row in enumerate(data, 1):
            try:
                if not isinstance(row, dict):
                    raise ValueError('Registro no es un objeto')
                
                items = row.get('string_list_data')
                
                if not isinstance(items, list) or not items:
                    raise ValueError('Falta string_list_data o esta vacio')
                
                for j, item in enumerate(items, 1):
                    if not isinstance(item, dict):
                        raise ValueError('La entrada interna no es un objeto')
                    
                    candidates = {}
                    
                    if item.get('value') not in (None, ''):
                        candidates['value'] = normalize(item['value'])
                    
                    if item.get('href') not in (None, ''):
                        candidates['href'] = from_url(item['href'])
                    
                    # title solo se utiliza en los registros de una cuenta
                    if len(items) == 1 and row.get('title') not in (None, ''):
                        candidates['title'] = normalize(row['title'])
                    
                    if not candidates:
                        raise ValueError('No se encontró un identificador')
                    
                    if len(set(candidates.values())) != 1:
                        raise ValueError(f'Identificadores contradictorios: {candidates}')
                    
                    name = next(iter(candidates.values()))
                    entries += 1
                    source = {
                        'archivo': str(path),
                        'registro': i, 
                        'entrada': j,
                        'timestamp': item.get('timestamp'), 
                        'campos': list(candidates)
                    }

                    if name in users:
                        duplicates[name] += 1
                    
                    users.setdefault(name, []).append(source)
            
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValueError(f'{path.name}, registro {i}: {exc}') from exc
        
        stats.append({'archivo': str(path), 'registros': len(data), 'entradas': entries})
    
    if numbered:
        if len(set(numbered)) != len(numbered) or min(numbered) < 1:
            raise ValueError(f'Numeración inválida o repetida de archivos de {LABELS[role]}')
        
        # Evita crear un rango gigante si hay un nombre anómalo.
        if sorted(numbered) != list(range(1, len(numbered)+1)):
            raise ValueError(f'Faltan partes de {LABELS[role]}: seleccionadas {sorted(numbered)}')
        
        if plain:
            warnings.append(f'Se mezclaron archivos numerados y sin numerar de {LABELS[role]}; verifica que sean de una misma exportacion')
        
        warnings.append(f'No se puede saber si existe una parte posterior no seleccionada de {LABELS[role]}.')
    
    if duplicates:
        warnings.append(f'{LABELS[role]}: {sum(duplicates.values())} entradas duplicadas por usuario')
    
    if not users:
        warnings.append(f'Lista de {LABELS[role]} vacia: confirma que sea correcto')
    
    return users, {'archivos': stats, 'usuarios_unicos': len(users), 'duplicados': dict(duplicates)}


def compare(followers, following, output, expected_followers=None, expected_following=None):
    warnings = []
    
    if {Path(p).resolve() for p in followers} & {Path(p).resolve() for p in following}:
        raise ValueError('No puedes utilizar el mismo archivo para las dos categorías')
    
    a, sa = read_role(followers, 'followers', warnings)
    b, sb = read_role(following, 'following', warnings)
    
    for expected, actual, role in [(expected_followers, len(a), 'seguidores'), (expected_following, len(b), 'seguidos')]:
        if expected is not None and expected != actual:
            warnings.append(f'Conteo de {role}: esperado {expected}; JSON {actual}. Revisa archivos y fecha.')
    
    A, B = set(a), set(b)
    groups = {'no_me_siguen': B-A, 'no_los_sigo': A-B, 'mutuos': A&B}
    assert len(A) == len(groups['no_los_sigo']) + len(groups['mutuos'])
    assert len(B) == len(groups['no_me_siguen']) + len(groups['mutuos'])
    assert sum(map(len, groups.values())) == len(A|B)
    
    warnings.append('Los resultados describen los archivos, no el estado en vivo. No se verifica cuenta de origen, fecha de exportación ni completitud total.')
    
    summary = {
        'seguidores': len(A), 
        'seguidos': len(B), 
        'cuentas_unicas': len(A|B),
        **{k: len(v) for k,v in groups.items()}
    }
    audit = {
        'resumen': summary, 
        'seguidores': sa, 
        'seguidos': sb, 
        'advertencias': warnings,
        'generado_utc': datetime.now(timezone.utc).isoformat()
    }
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    
    # Evita sobrescribir resultados anteriores.
    if any((out / name).exists() for name in ['comparacion.csv', 'auditoria.json'] + [k+'.csv' for k in groups]):
        raise ValueError('La carpeta ya contiene resultados. Elige una carpeta vacia o diferente que no los tenga.')
    
    fields = ['usuario', 'perfil', 'me_sigue', 'lo_sigo', 'categoria', 'origen_seguidores', 'origen_seguidos']
    def write_csv(path, names):
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(fields)
            
            for name in sorted(names):
                group = 'mutuos' if name in A&B else ('no_me_siguen' if name in B else 'no_los_sigo')
                writer.writerow([name, 'https://www.instagram.com/'+name+'/', int(name in A), int(name in B), group,
                    json.dumps(a.get(name, []), ensure_ascii=False), json.dumps(b.get(name, []), ensure_ascii=False)])
    
    write_csv(out/'comparacion.csv', A|B)
    
    for group, names in groups.items():
        write_csv(out/(group+'.csv'), names)
    
    (out/'auditoria.json').write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding='utf-8')
    
    return audit


def summary_text(audit):
    return '\n'.join(f'{k.replace("_", " ").capitalize()}: {v}' for k,v in audit['resumen'].items()) + '\n\nAdvertencias:\n' + '\n'.join(audit['advertencias'])


def gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, simpledialog
    root = tk.Tk(); root.withdraw()
    
    try:
        messagebox.showinfo('Instagram', 'Selecciona TODOS los JSON de seguidores de una misma exportación (followers_1, followers_2, etc.).')
        a = filedialog.askopenfilenames(title='Seguidores', filetypes=[('JSON', '*.json')])
        if not a: return
        
        messagebox.showinfo('Instagram', 'Selecciona el o los JSON de seguidos de esa misma exportación (following).')
        b = filedialog.askopenfilenames(title='Seguidos', filetypes=[('JSON', '*.json')])
        if not b: return
        
        ea = simpledialog.askinteger('Control opcional', 'Cantidad de seguidores al exportar (Cancelar si no la sabes):', minvalue=0)
        eb = simpledialog.askinteger('Control opcional', 'Cantidad de seguidos al exportar (Cancelar si no la sabes):', minvalue=0)
        directory = filedialog.askdirectory(title='Selecciona dónde guardar los resultados')
        if not directory: return
        
        output = Path(directory)/('Instagram_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        audit = compare(a,b,output,ea,eb)
        messagebox.showinfo('Resultados', summary_text(audit)+'\n\nGuardado en:\n'+str(output))
    
    except Exception as exc:
        messagebox.showerror('No se pudo completar la comparación', str(exc))
    
    finally:
        root.destroy()


def main():
    if len(sys.argv) == 1:
        gui(); return
    
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--followers', nargs='+', required=True)
    parser.add_argument('--following', nargs='+', required=True)
    parser.add_argument('--output', default='resultados_instagram')
    parser.add_argument('--expected-followers', type=int)
    parser.add_argument('--expected-following', type=int)
    args = parser.parse_args()
    
    if any(v is not None and v < 0 for v in (args.expected_followers, args.expected_following)):
        parser.error('Los conteos esperados no pueden ser negativos')
    
    try:
        audit = compare(args.followers,args.following,args.output,args.expected_followers,args.expected_following)
    
    except (ValueError, OSError) as exc:
        parser.exit(1, f'Error: {exc}\n')
    
    print(summary_text(audit))

if __name__ == '__main__':
    main()
