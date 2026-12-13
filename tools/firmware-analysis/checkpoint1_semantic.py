# Copyright (c) 2026 Cristiano Maranci (IZ0IEN)
# SPDX-License-Identifier: MIT
"""Mappa semantica selettiva e verifiche incrociate, solo artefatti derivati."""
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import argparse

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('stock_body', type=Path)
parser.add_argument('analysis_dir', type=Path, help='local scratch directory containing the checkpoint evidence')
args = parser.parse_args()
OUT = args.analysis_dir

def load(name):return json.loads((OUT/name).read_text())
symbols=load('symbols_upstream.json')
gh=load('ghidra_selected.json')
static=load('static_evidence.json')
reopen=load('reopen.json')
assert reopen['project_reopened_read_only'] and reopen['functions_verified']==49
assert 'CP1_TABLES_OK pointer_fields=140' in (OUT/'ghidra_finalize_corrected.log').read_text()
for name in ['ghidra_finalize_corrected.log','ghidra_reopen.log','ghidra_reopen_final.log']:
    assert not re.search(r'ERROR|SCRIPT ERROR|error:',(OUT/name).read_text()),name
BASE=0x20005000
body=args.stock_body.read_bytes()
byname={s['name']:s for s in gh['selected']}
byaddr={int(s['address'],16):s['name'] for s in gh['selected']}
def word(a):return struct.unpack_from('<I',body,a-BASE)[0]
gnu={int(m[1],16):(m[2],m[3].lower()) for m in re.finditer(
    r'^\s*([0-9a-f]{8}):\s+([0-9a-f]{8})\s+(\S+)',(OUT/'gnu_arm.txt').read_text(),re.M)}
aliases={('push','stmdb'),('mov','cpy'),('pop','ldmia'),('lsr','mov'),('push','str'),
         ('pop','ldr'),('sub','adr'),('stm','stmia'),('add','adr'),('lsl','mov'),('lsrs','movs')}
comparisons={};branches={};literal_checks={};edges={}
for s in gh['selected']:
    for ins in s.get('instructions',[]):
        a=int(ins['address'],16)
        assert ins['TMode']=='0' and ins['length']==4
        if a in gnu:
            raw,mn=gnu[a]
            assert word(a)==int(raw,16)
            hm=ins['mnemonic'].lower()
            assert mn==hm or (mn,hm) in aliases,(hex(a),mn,hm)
            comparisons[a]=dict(address=hex(a),gnu=mn,ghidra=hm,word=raw,
                                 equivalent_mnemonic_alias=mn!=hm)
        w=word(a)
        if w&0x0e000000==0x0a000000:
            imm=w&0xffffff
            if imm&0x800000:imm-=1<<24
            target=a+8+(imm<<2)
            if w>>28==15:target+=(w>>23)&2
            refs=[r for r in ins['refs'] if 'CALL' in r['type'] or 'JUMP' in r['type']]
            if refs:
                assert any(r['to']==f'{target:08x}' for r in refs),(hex(a),hex(target),refs)
                branches[a]=dict(site=hex(a),target=hex(target),ghidra_refs=refs)
                if target in byaddr:
                    edges[a]=dict(site=hex(a),target=hex(target),target_name=byaddr[target],source_function=s['name'])
        if w&0x0f7f0000==0x051f0000:
            target=a+8+((w&0xfff) if w&0x800000 else -(w&0xfff))
            refs=[r for r in ins['refs'] if r['to']==f'{target:08x}']
            if refs and BASE<=target<=BASE+len(body)-4:
                assert any(r.get('word_le_at_target')==f'{word(target):x}' for r in refs)
                literal_checks[a]=dict(site=hex(a),literal=hex(target),value=hex(word(target)))

for s in symbols:
    g=byname[s['name']]
    if s['kind']=='function':
        assert g['function_entry']==s['address'][2:]
        assert int(s['address'],16) in comparisons,s['name']
for n,command in [('fw_file_open',15),('fw_file_close',16),('fw_file_read',17),
                  ('fw_file_seek',19),('fw_dir_open',6),('fw_dir_close',7),('fw_dir_read',9)]:
    g=byname[n]
    assert any(i['text']==f'mov r5,#0x{command:x}' for i in g['instructions'])
    assert any(r['to']=='200bc048' and 'CALL' in r['type'] for i in g['instructions'] for r in i['refs'])
for probe in gh['mode_probes']:
    if probe['address']=='200fe2ec':assert probe['instructions'][0]['TMode']=='1'
    else:assert all(i['TMode']=='0' and i['length']==4 for i in probe['instructions'])

new_record=0x2018ed48+0x881*20
gap_end=0x201998cc
assert not any(body[new_record-BASE:gap_end-BASE])
low_record=0x2018ed48+0x81*20
low_fields=struct.unpack_from('<5I',body,low_record-BASE)
menu_check=dict(new_catalog_index='0x881',new_record=hex(new_record),
    gap_end_exclusive=hex(gap_end),zero_bytes=gap_end-new_record,
    truncated_index='0x81',truncated_record=hex(low_record),truncated_record_zero=not any(low_fields),
    truncated_record_fields=[hex(x) for x in low_fields],
    low_catalog_records=[dict(index=hex(i),address=hex(0x2018ed48+i*20),
        fields=[hex(x) for x in struct.unpack_from('<5I',body,0x2018ed48+i*20-BASE)]) for i in range(0x81,0x93)],
    note='Controllo statico dei presupposti del loader upstream; nessuna patch applicata.')

roles={
 'fw_civ_tx_pump':'Pompa CI-V stock preservata dall’hook idle (identità semantica upstream).',
 'fw_file_open':'Wrapper RPC open: ID 0x0f, chiamata a 0x200bc048.',
 'fw_file_read':'Wrapper RPC read: ID 0x11, chiamata a 0x200bc048.',
 'fw_file_close':'Wrapper RPC close: ID 0x10, chiamata a 0x200bc048.',
 'fw_file_seek':'Wrapper RPC seek: ID 0x13, chiamata a 0x200bc048.',
 'fw_dir_open':'Wrapper RPC opendir: ID 6, chiamata a 0x200bc048.',
 'fw_dir_read':'Wrapper RPC readdir: ID 9, chiamata a 0x200bc048.',
 'fw_dir_close':'Wrapper RPC closedir: ID 7, chiamata a 0x200bc048.',
 'fw_rpc_wait':'Attesa del completamento RPC; parametro 0x46 documentato come selettore errori, non timeout.',
 'fw_ui_input_poll_tick':'Chiama touch 0x20064944, scanner tasti e long-press 0x2002eec8.',
 'fw_ssif_rx0L_ring_push36':'Copia 0x48 byte per blocco, 8 posizioni, indice a ring+0x240; literal 0x20060700 → 0x203fbdc0.',
 'fw_operating_mode_change_dispatch':'Cambio schermata/categoria; chiamato dall’attivazione righe SET.',
 'fw_ui_show_message_dialog':'Imposta callback a stato+8/+0xc e flag; literal 0x2001a04c → 0x2039c584.',
 'settings_list_builder':'Costruzione lista SET da registry; ruolo documentato, corpo Ghidra con code condivise.',
 'settings_list_page_fill':'Renderer SET; puntatore render dei descrittori SD CARD e PLAYER SET.',
 'settings_list_row_label_ptr':'Seleziona label: catalogo stride 0x14, descrittori stride 0x18, impostazioni stride 0x40.',
 'settings_list_activate_row':'Per tipo 3 carica action dal catalogo e BX r0 a 0x2003f1ec; per tipo 1/2 cambia schermata.',
 'settings_catalog_call_query':'Query di disponibilità riga catalogo, secondo layout upstream.',
 'settings_list_touch_row_cmd_handler':'Handler tap riga SET: prepara rilascio/hold; riferimenti da tabelle indirette.',
 'meter_type_commit_direct_value':'Callback record menu 13; commit diretto del valore secondo upstream.',
 'select_screen_commit_via_setter':'Callback record menu 14; commit tramite setter secondo upstream.',
 'menu_item_confirm_and_cycle_state':'Richiesta conferma e stato ciclico; chiama dialogo 0x200198bc.',
 'menu_cycle_state_confirm_callback':'Callback del dialogo di conferma; indirizzo e flusso A32 verificati.',
 'FUN_2004f5a0':'Init widget QUICK MENU: campo +4 del record 1.',
 'FUN_2004f610':'Attivazione elemento widget: campo +0xc dei record QUICK/MEMORY.',
 'FUN_2004f688':'Scansione posizioni widget: campo +0x10 dei record QUICK/MEMORY.',
 'FUN_2004f250':'Helper disponibilità widget; attribuzione upstream, non il target dei callback +0x14 campionati.',
 'ui_graphics_lifecycle_task':'Task ciclo grafico EGL; chiamata a startup 0x20079240.',
 'graphics_stack_startup_egl_openvg':'Startup grafico, stringa vgStartUp; interworking BLX 0x20079274 → Thumb 0x200fe2ec.',
 'scif3_frame_dispatch_by_type':'Dispatcher front panel; riferimento al buffer 0x203dcab6.',
 'FUN_200640c8':'Legge tag +0x13 e X/Y BE16 da +0x14; sentinel 9999/9999 su tag diverso.',
 'FUN_20064944':'Macchina stati touch; chiama lettura coordinate e hit-test.',
 'FUN_20064884':'Hit-test touch; corpo Ghidra con code condivise, confini C non stabiliti.',
 'FUN_20064120':'Confronto coordinate/rettangoli touch; indirizzo e chiamanti verificati.',
 'key_event_resolve_and_route':'Risoluzione/routing eventi tasti; export limitato a 512 istruzioni.',
 'system_command_dispatch':'Dispatcher comandi: limite 0x117 (279) e lookup in tabella.',
 'FUN_2002eec8':'Tick long-press, chiamato da ui_input_poll_tick.',
 'FUN_20035db8':'Rilascio tap SET; chiama settings_list_activate_row.',
 'ssif0_rx_pump_dx_rec':'Estrae 0x24 campioni int16 per canale; BL ring RX a 0x200606d8.',
 'qso_recorder_rx_audio_block':'Consumer registratore/scope RX documentato; frequenze non misurate localmente.',
 'file_rpc_post_command':'Accodamento RPC, ring di messaggi e sincronizzazione osservati nel codice.',
 'sdcard_file_rpc_dispatch_task':'Task RPC file, puntatore descrittore a 0x201988ac; ruolo upstream, scheduling non provato.',
 'FUN_200221cc':'Lookup directory stock; usa la famiglia RPC di enumerazione.',
 'vfs_open':'Entry VFS open documentata; codice A32 e chiamanti confermati.',
 'vfs_open_ex':'Variante VFS open estesa documentata; semantica completa non rivalidata.',
 'vfs_read_record':'Entry VFS read documentata; codice A32 e chiamanti confermati.',
 'vfs_close':'Entry VFS close documentata; codice A32 e chiamanti confermati.',
 'vfs_read_dir_entry':'Entry VFS readdir documentata; trampolino B 0x200cbb00.',
 'reset_handler':'Target del vettore reset; MRC p15 e sequenza A32 confermati.',
 'fw_fp_regs':'Buffer front panel; literal 0x20064dc0 e accessi touch. Fuori dal raw, contenuto runtime assente.',
 'fw_fp_latched':'Shadow front panel documentata; literal presenti nel body. Fuori dal raw.',
 'fw_tick_ms':'Contatore tick documentato; frequenza 1 kHz non misurata qui.',
 'fw_settings_registry':'Registry categorie: SD CARD cat 0x18, 8 voci, lista 0x201990bc.',
 'fw_settings_catalog':'Catalogo righe {action,query,flags,en,jp}, stride 20; callback/label SD risolti.',
 'fw_screen_descriptors':'Descrittori stride 24; SD CARD e PLAYER SET condividono render 0x20042f3c.',
 'fw_current_screen':'Byte schermata corrente documentato; fuori dal raw, runtime assente.',
 'fw_list_cursor':'Cursore lista a stato+0xa, letto/scritto dall’attivazione riga.',
 'fw_dialog_items':'Tabella item popup; item 0x66 di tipo 1 seleziona message 0x53.',
 'fw_message_records':'Record popup stride 0x4c; puntatori alle stringhe OK e testo stock risolti.',
 'fw_dialog_state':'Stato popup con callback +8/+0xc; literal a 0x2001a04c. Fuori dal raw.',
 'g_system_command_table':'Tabella comandi front panel documentata; dispatch limite 279.',
 'generic_menu_widget_table':'Widget stride 0x48; record e puntatori verificati in static_evidence.json.',
 'SD_CARD_registry_entry':'Tre word osservati: 8, 0x201990bc, 0.',
 'SD_CARD_list':'8 word tipo/val; 6 label da catalogo, 1 da screen descriptor, 1 tipo 2.',
 'RX_ring':'Base 0x203fbdc0 dal literal 0x20060700; contenuto runtime non presente nel raw.',
 'FW_VDC5_GR2':'Base registri piano GR2 dichiarata dall’header SDK; nessun MMIO importato o manuale rivalidato.',
 'FW_VDC5_GR3':'Base registri piano GR3 dichiarata dall’header SDK; nessun MMIO importato o manuale rivalidato.',
 'idle_call_site':'BL stock 0x20011384; sostituzione upstream hb_idle_hook solo documentata.',
 'input_call_site':'BL stock 0x2002fca8; sostituzione upstream hb_input_hook solo documentata.',
 'audio_call_site':'BL stock 0x2005fb28; sostituzione upstream hb_audio_hook solo documentata.'}
assert set(roles)==set(byname)
high_semantics={'fw_file_open','fw_file_close','fw_file_read','fw_file_seek','fw_dir_open','fw_dir_read','fw_dir_close',
 'fw_ui_input_poll_tick','fw_ssif_rx0L_ring_push36','fw_ui_show_message_dialog','settings_list_page_fill',
 'settings_list_row_label_ptr','settings_list_activate_row','FUN_2004f5a0','FUN_2004f610','FUN_2004f688',
 'graphics_stack_startup_egl_openvg','FUN_200640c8','FUN_20064944','FUN_20035db8','ssif0_rx_pump_dx_rec',
 'file_rpc_post_command','reset_handler','fw_fp_regs','fw_settings_registry','fw_settings_catalog',
 'fw_screen_descriptors','fw_list_cursor','fw_dialog_items','fw_message_records','fw_dialog_state',
 'generic_menu_widget_table','SD_CARD_registry_entry','SD_CARD_list','RX_ring',
 'idle_call_site','input_call_site','audio_call_site'}
mapped=[]
for s in symbols:
    g=byname[s['name']];a=int(s['address'],16)
    ranges=re.findall(r'\[([0-9a-f]+), ([0-9a-f]+)\]',g.get('body_ranges',''))
    issues=[]
    if len(ranges)>1:issues.append('Corpo Ghidra disgiunto: possibili code condivise/ricostruzione imprecisa; confini non definitivi.')
    if ranges and int(ranges[0][0],16)!=a:issues.append('Il corpo Ghidra comprende indirizzi precedenti all’entry nominata.')
    if g.get('instructions_truncated'):issues.append('Export istruzioni limitato a 512; non è il corpo completo.')
    if not s['in_body']:issues.append('Fuori dal blocco raw; nessun contenuto runtime o MMIO ricreato.')
    if 'decompiled' in g:issues.append('Pseudocodice ausiliario: tipi, return e tail-call inferiti non certificano la ABI.')
    item=dict(name=s['name'],address=s['address'],kind=s['kind'],subsystem=s['subsystem'],
              role=roles[s['name']],label_origin=s['label_origin'],
              confidence_address='media' if s['name'].startswith('FW_VDC') else 'alta',
              confidence_semantics='alta' if s['name'] in high_semantics else 'media',
              confidence_runtime='non verificata',source_refs=s['evidence_upstream'],
              observed=dict(in_raw=s['in_body'],gnu_entry=comparisons.get(a),
                            ghidra_xrefs=g['xrefs_to'],raw_pointer_hits=static['raw_pointers'][s['name']],
                            ghidra_body_ranges=g.get('body_ranges')),limitations=issues)
    mapped.append(item)
verification=dict(gnu_ghidra_unique_instructions=len(comparisons),
                  mnemonic_aliases=sum(i['equivalent_mnemonic_alias'] for i in comparisons.values()),
                  direct_branches_verified=len(branches),pc_literal_loads_verified=len(literal_checks),
                  comparisons=list(comparisons.values()),branches=list(branches.values()),
                  literals=list(literal_checks.values()),rpc_wrapper_ids_verified=7,
                  reopen=reopen)
(OUT/'verification.json').write_text(json.dumps(verification,indent=2)+'\n')
result=dict(scope='Checkpoint 1, baseline statica RX/UI; nessuna validazione dinamica o hardware.',
            symbols=mapped,loader_hooks=static['hooks'],loader_menu_validation=menu_check,
            selected_edges=list(edges.values()),
            recovered_main_idle_loop=dict(entry='0x20052e30',evidence='Ghidra contiene entrambi i siti input/idle; attribution sdk/loader/README.md:29-33'),
            loader_new_hook_addresses=None,
            note_loader='hb_* appartengono al sorgente del loader aggiunto, non al body stock: indirizzi non assegnati senza build.',
            upstream_commit=load('preflight.json')['references']['ic7300-homebrew']['commit'])
(OUT/'semantic_map.json').write_text(json.dumps(result,indent=2)+'\n')
(OUT/'semantic_map.tsv').write_text('nome\tindirizzo\ttipo\tarea\tconf_indirizzo\tconf_semantica\truolo\n'+''.join(
    '\t'.join([s['name'],s['address'],s['kind'],s['subsystem'],s['confidence_address'],s['confidence_semantics'],s['role']])+'\n' for s in mapped))

lines=['# Checkpoint 1 — baseline Ghidra e mappa semantica',
 '\n**Esito: completato. Gate 1 raggiunto; arresto prima del checkpoint 2.**',
 '\n## Base verificata',
 '\nProgetto locale: `ghidra_projects/IC7300_142_baseline_cp1.gpr`, programma `body.bin`. '
 'Ghidra 12.2, `ARM:LE:32:v7`, compiler spec `default`, massimo 2 CPU e heap 1536 MiB. '
 'Import con `BinaryLoader -loader-baseAddr 20005000`, inizialmente `-noanalysis`.',
 '\n**Osservato:** un blocco raw inizializzato RWX da `0x20005000` a `0x20395b17` inclusi '
 '(3.738.392 byte). RWX è la proprietà del blocco importato, non una verifica dei permessi MMU. '
 'BinaryLoader lascia il metadato `Program.imageBase=0`; il blocco e tutti gli indirizzi usano '
 'correttamente `0x20005000`. Nessun rebase o spostamento successivo.',
 '\nOtto vettori A32 `LDR PC,[PC,#0x18]`; reset `0x20005050`. '
 'Entry esterne del progetto: gli 8 vettori e il reset. RAM runtime oltre il raw e MMIO '
 'hanno solo label di riferimento; nessun blocco/contenuto sintetico aggiunto.',
 f'\nRiaperte e verificate in sola lettura **49 funzioni selezionate**, 3 chiamate hook e la transizione Thumb. '
 f'Ghidra riconosce {gh["total_functions"]} funzioni totali: è un risultato automatico, non una verifica semantica di tutte. '
 f'GNU e Ghidra concordano su **{len(comparisons)} istruzioni A32 distinte**, ammesse le alias di mnemonico; '
 f'{len(branches)} destinazioni branch e {len(literal_checks)} load PC-relative verificati separatamente con `struct`.',
 '\nSHA-256 del body originale e dei byte estratti dalla memoria del progetto riaperto: '
 '`4686728c9d1f7249b6278a29686a40b8fa5e527bd2428a76a33cd9395178c9a4`. '
 'L’uguaglianza comprova integrità dei byte, non compatibilità ABI.',
 '\n## Criterio di evidenza e confidenza',
 '\n**Osservato** indica byte, disassemblato, word, stringhe o riferimenti locali. '
 '**Documentato** indica un’attribuzione del clone upstream; i nomi importati non sono simboli di debug '
 'proprietari né prova indipendente della semantica. **Ipotizzato** riguarda confini funzione e tipi '
 'automatici, comportamento runtime non eseguito e interpretazioni non risolte.',
 '\nLa tabella distingue confidenza nell’indirizzo e nel ruolo: **alta** quando una relazione semantica '
 'specifica è confermata da byte/call/literal/tabella; **media** quando il codice o puntatore coincide '
 'ma il significato completo resta upstream. Nessuna voce ha confidenza runtime convalidata. '
 '“Alta” non certifica l’intera funzione o la firma C. Gli alias descrittivi locali sono marcati nel JSON.',
 '\nFonti upstream fissate a `84fb65b457f00bddcf5fb3d044e9f29dad3be48b`. '
 'Il JSON conserva file, riga e testo di ogni occorrenza per ciascun simbolo; il TSV facilita filtri e confronti.',
 '\n## Hook loader verificati sullo stock',
 '\n| Sito ARM | Byte LE | Destinazione stock | Hook sorgente upstream | Confidenza |',
 '|---|---|---|---|---|',
 '| `0x20052f24` | `5f73ffeb` | `ui_input_poll_tick` `0x2002fca8` | `hb_input_hook` | Alta sul BL stock |',
 '| `0x20052f64` | `06f9feeb` | `civ_tx_pump` `0x20011384` | `hb_idle_hook` | Alta sul BL stock |',
 '| `0x200606d8` | `12fdffeb` | `ssif_rx0L_ring_push36` `0x2005fb28` | `hb_audio_hook` | Alta sul BL stock |',
 '\nI primi due siti appartengono localmente a `main_idle_loop`, entry recuperata `0x20052e30`; '
 'il terzo è nella regione di `ssif0_rx_pump_dx_rec`, entry `0x20060614`. '
 'Il nome `civ_tx_pump` riguarda la coda seriale CI-V stock richiamata dall’hook; qui nessuna trasmissione RF o seriale eseguita.',
 '\n**Documentato e letto nel sorgente, non eseguito:** idle preserva la pompa stock e chiama l’app; '
 'input salta il polling quando l’app possiede l’input e riallinea lo shadow tasti; audio preserva '
 'il push stock e passa 36 campioni al callback. Questi `hb_*` non esistono nel body stock. '
 'La base prevista del loader è `0x20600000`, non un indirizzo assegnabile a ogni hook. '
 'Non sono stati compilati loader/app né prodotti indirizzi o immagini nuove.',
 f'\nLa quarta integrazione del loader è una modifica dati al menu SD: registry `0x20199500` '
 f'osservato `{{8,0x201990bc,0}}`; padding `{hex(new_record)}..{hex(gap_end)}` '
 f'(estremo finale escluso, {gap_end-new_record} byte) tutto zero. **Non confermata** invece '
 f'la pretesa upstream di record bassi vuoti dopo troncamento dell’indice: `0x81` a `{hex(low_record)}` '
 f'contiene quattro word zero e `0x2004faa4`; `0x82` contiene altri puntatori di codice. '
 'Nessuna patch applicata e nessuna deduzione di sicurezza del loader.',
 '\n## Mappa selettiva',
 '\nOgni riga rimanda per nome a `checkpoint1/semantic_map.json` e `ghidra_selected.json`; '
 'i riferimenti upstream completi sono in `symbols_upstream.json`. '
 '`X` = xref Ghidra; `P` = occorrenze raw del word (candidati, non xref eseguibili). '
 'Le stringhe e tabelle sono in `static_evidence.json`.',
 '\n| Area / tipo | Simbolo | Indirizzo | Ruolo ed evidenza | Indirizzo / semantica | X / P |',
 '|---|---|---|---|---|---|']
for s in mapped:
    o=s['observed'];lines.append(f'| {s["subsystem"]} / {s["kind"]} | `{s["name"]}` | `{s["address"]}` | {s["role"]} | {s["confidence_address"]} / {s["confidence_semantics"]} | {len(o["ghidra_xrefs"])} / {len(o["raw_pointer_hits"]["exact_word_hits"])} |')
lines += ['\n## Relazioni semantiche confermate',
 '\n**GUI:** SD CARD (`screen 0x2f`, descrittore `0x201900c4`) e PLAYER SET '
 '(`screen 0x63`, `0x201905a4`) puntano al renderer SET `0x20042f3c`. '
 'Il catalogo `0x2018ed48` collega label e callback; `settings_list_row_label_ptr` usa stride '
 '20 e offset `+0xc` per la label. L’attivazione tipo 3 carica l’action e fa `BX r0` '
 'a `0x2003f1ec`: il pseudocodice segnala una jumptable non recuperata, ma l’istruzione e il '
 'layout osservati supportano l’indirezione. Il popup item `0x66` a `0x2018bf50` seleziona '
 'record `0x53`, tipo 1, con testo stock e pulsante OK; gli indici sono verificati nei byte.',
 '\n**Touch:** `main_idle_loop` → `0x2002fca8` → macchina stati `0x20064944` → '
 '`0x200640c8` / hit-test `0x20064884`, `0x20064120`. Il literal `0x20064dc0` contiene '
 '`0x203dcab6`; lettura tag a `+0x13`, coordinate a `+0x14` in big endian, sentinel '
 '`0x270f` per tag non corrispondente. Non sono stati verificati tocchi runtime o calibrazione.',
 '\n**Audio RX:** il pump `0x20060614` estrae `0x24` valori a 16 bit per blocco; '
 'il BL `0x200606d8` porta a `0x2005fb28`, che copia `0x48` byte in uno degli 8 slot '
 'della ring `0x203fbdc0`. Il consumer `0x20067254` e le frequenze 48 kHz/12 kHz sono '
 'documentati upstream. Il sorgente SDK `sdk/runtime/audio.c:32-74` descrive/implementa '
 '36 campioni a 48 kHz → 9 a 12 kHz con aggregazione di 4; nessuna frequenza, latenza o '
 'continuità è stata misurata in questa sessione. La sorgente può contenere sidetone durante TX '
 'secondo upstream: l’analisi qui riguarda il percorso RX.',
 '\n**SD:** verificati tutti i 7 ID RPC elencati nella mappa e i rispettivi BL a '
 '`file_rpc_post_command`. Il descrittore a `0x201988ac` contiene l’entry task `0x200b9c00`. '
 'Il menu ha 8 righe; il campo tipo 2/val 325 è conservato senza indovinare il layout '
 'ulteriore. Le entry VFS sono confermate come codice/chiamanti; la loro ABI e le '
 'proprietà complete di allocazione/error handling restano da rivalidare.',
 '\n## Discrepanze e limiti',
 '\n- `notes/ui-menu.md:49` descrive callback `+0x14` come thunk Thumb di 4 byte verso '
 '`0x2004f250`. I record 1–4 contengono invece puntatori pari a `0x2004f748`, '
 '`0x2004f754`, `0x2004f760`, `0x2004f76c`. GNU e Ghidra confermano sequenze A32 '
 '`LDR; LDRB; B` da 12 byte; il primo va a `0x2004f560`, gli altri a `0x20041448`. '
 'L’attribuzione vecchia non viene promossa a fatto.',
 '- Nei record QUICK 2–4 il campo `+0x34` punta a `0x20359e5c`, stringa vuota, '
 'non a “VOICE TX RECORD” come nella stessa nota. Una sola occorrenza ASCII di '
 '“QUICK MENU” è presente, con più riferimenti di tabella alla medesima stringa.',
 '- `notes/ui-menu.md:141-145` indica l’indice basso `0x81` come record vuoto e il '
 'quartiere `0x81–0x92` senza collisioni. I byte locali smentiscono la lettura “tutto zero”: '
 'il primo record contiene `0x2004faa4` nell’ultima word, il successivo contiene '
 '`0x2004f54c`, `0x2004f554`, `0x2004f558`. Il troncamento è osservabile nel '
 '`LDRB r7,[r4,#2]` a `0x2003fe28`, ma questa funzione restituisce l’indice e '
 'non dereferenzia direttamente il catalogo. L’effetto sui consumer resta da seguire; '
 'la pretesa di innocuità non è convalidata. Richiede verifica separata prima del futuro gate SDK.',
 '- Il firmware contiene davvero codice misto: `BLX` A32 a `0x20079274` → '
 '`0x200fe2ec`, dove GNU Thumb e Ghidra `TMode=1` concordano. Non è stato imposto '
 'ARM all’intera immagine.',
 '- Vari corpi Ghidra includono code disgiunte o indirizzi prima dell’entry: per esempio '
 '`ssif0_rx_pump_dx_rec` include intervalli a `0x2005fc24` e `0x200605e4`; '
 '`vfs_read_dir_entry` include `0x200cbb00`. Non sono confini C certificati. '
 'Il decompilatore può espandere ulteriormente i salti di coda e inferire return errati '
 '(alcuni wrapper appaiono `void`); fanno fede le istruzioni agli indirizzi espliciti, '
 'le tabelle e i branch verificati. Non sono state imposte firme C dalla sola documentazione.',
 '- Un export è limitato a 512 istruzioni (`key_event_resolve_and_route`); gli xref sono '
 'limitati a 500 per simbolo (nessun simbolo raggiunge il limite). Nessun dump globale.',
 '- Prime esecuzioni degli helper hanno prodotto errori di contesto, compilazione API Java '
 'e conflitto con dati stringa già riconosciuti. Correzioni circoscritte completate; '
 'Ghidra può restituire exit 0 anche con errori script: i marker di successo e l’assenza '
 'di ERROR negli ultimi passaggi sono verificati separatamente. Due rilevamenti PNG invalidi '
 'dell’analisi automatica sono conservati nel log e non usati come evidenza.',
 '\n## Riproduzione e artefatti',
 '\nI comandi esatti, timeout, exit status, campioni disco e hash dei log sono in '
 '`checkpoint1/commands.jsonl` e nel SESSION_LOG. Gli script `checkpoint1_inventory.py`, '
 '`checkpoint1_static.py`, `checkpoint1_semantic.py` usano la standard library. '
 'Gli script Java `Cp1Import`, `Cp1Seed`, `Cp1Tables`, `Cp1Export`, `Cp1Reopen` operano '
 'solo sul progetto derivato; nessuno script del riferimento è stato eseguito.',
 '\nPer consultare il progetto usare Ghidra 12.2 con `IC7300_142_baseline_cp1.gpr`. '
 'Per riprodurre da zero usare un nome progetto e una directory output nuovi con le stesse '
 'opzioni registrate: import senza analisi, seed, analisi, typing tabelle, export e riapertura '
 'read-only. Non usare `-overwrite` sull’originale o su un progetto preesistente. '
 'Gli helper non sono una pipeline verso checkpoint successivi.',
 '\nIl manifest finale `checkpoint1/SHA256SUMS` copre report, script, risultati selettivi e '
 'file persistenti del progetto (escluso il manifest stesso e i log di chiusura successivi). '
 'Nessun firmware proprietario viene copiato nel report o redistribuito.',
 '\n## Gate e passo successivo',
 '\nNessun blocker residuo per la consultazione della baseline e degli indirizzi selezionati. '
 'Restano espliciti i limiti semantici, ABI, confini funzione e runtime sopra descritti. '
 'La discrepanza sugli indici catalogo bassi è una verifica aperta per il futuro gate SDK, '
 'non un motivo per modificare il loader durante questo checkpoint. '
 'Checkpoint 2 richiede una nuova istruzione: persistono dipendenze QEMU e budget disco '
 'da risolvere come già nel checkpoint 0. Questa sessione termina al checkpoint 1; '
 'nessuna build QEMU, installazione, patch firmware o connessione ad apparati.']
(OUT/'CHECKPOINT1_MAPPA_SEMANTICA.md').write_text('\n'.join(lines)+'\n')
print(json.dumps(dict(symbols=len(mapped),functions=49,gnu_instructions=len(comparisons),
 direct_branches=len(branches),literal_loads=len(literal_checks),rpc_wrappers=7,
 semantics_confidence=dict(collections.Counter(s['confidence_semantics'] for s in mapped)),
 menu_loader_check={k:v for k,v in menu_check.items() if k!='low_catalog_records'}),indent=2))
