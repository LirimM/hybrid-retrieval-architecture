# Performanca e prototipit në dy nyje fizike

`run_001` është identifikuesi i ekzekutimit të parë, jo një fazë e papërfunduar.
Eksperimenti i planifikuar u përfundua: 40 pyetje të dallueshme nga testimi
përfundimtar, secila në konfigurimet A–D dhe në dy mënyra ekzekutimi, pra 320
kërkesa të matura. Të 320 kërkesat përfunduan me sukses. Modeli gjenerues ishte
`qwen3.5:4b` në nyjën Dell; përzgjedhja, rirenditja, grafi dhe API-ja u
ekzekutuan në nyjën ThinkPad. Të dy nyjet regjistruan lidhjen si Ethernet.

## Tabela 1 — Koha e përgjigjes dhe kapaciteti i përpunimit

| Konfigurimi | Mënyra | Sukses / pyetje | Mesatarja (s) | Mediana (s) | P95 (s) | Kërkesa/min |
|---|---|---:|---:|---:|---:|---:|
| A | Sekuenciale | 40/40 | 6.01 | 2.34 | 18.50 | 9.99 |
| B | Sekuenciale | 40/40 | 29.57 | 28.58 | 47.45 | 2.03 |
| C | Sekuenciale | 40/40 | 118.35 | 124.98 | 165.05 | 0.51 |
| D | Sekuenciale | 40/40 | 134.50 | 142.29 | 174.03 | 0.45 |
| A | Dy kërkesa në proces | 40/40 | 12.16 | 10.83 | 24.76 | 9.82 |
| B | Dy kërkesa në proces | 40/40 | 57.02 | 54.08 | 85.48 | 2.09 |
| C | Dy kërkesa në proces | 40/40 | 239.06 | 251.31 | 328.56 | 0.50 |
| D | Dy kërkesa në proces | 40/40 | 263.78 | 287.24 | 329.30 | 0.45 |

Shkalla e përpunimit me dy kërkesa në proces, e ndarë me atë sekuenciale, ishte
0.98× për A, 1.03× për B, 0.98× për C dhe 1.00× për D. Kërkesat e dyta
mbivendoseshin me të parat në secilin grup konkurrent, por kjo nuk provon
inferencë të njëkohshme brenda Ollama. Koha aktive e grupit përjashton pauzat
ndërmjet segmenteve të rifilluara dhe kërkesat e nxehjes.

## Tabela 2 — Koha mesatare e komponentëve

| Konfigurimi | Mënyra | Përzgjedhja gjithsej (s) | Përgatitja e kontekstit (s) | Kërkesa HTTP te gjeneruesi (s) | API gjithsej (s) |
|---|---|---:|---:|---:|---:|
| A | Sekuenciale | — | — | 5.93 | 6.00 |
| B | Sekuenciale | 0.45 | 0.01 | 29.06 | 29.55 |
| C | Sekuenciale | 92.68 | 0.01 | 25.60 | 118.33 |
| D | Sekuenciale | 110.72 | 0.01 | 23.69 | 134.46 |
| A | Dy kërkesa në proces | — | — | 6.02 | 6.10 |
| B | Dy kërkesa në proces | 0.45 | 0.01 | 28.25 | 28.76 |
| C | Dy kërkesa në proces | 93.81 | 0.01 | 27.27 | 121.14 |
| D | Dy kërkesa në proces | 110.37 | 0.01 | 23.51 | 133.93 |

Koha e përzgjedhjes në C dhe D dominohet nga rirenditja semantike në CPU.
Konfigurimi D kryen dy kalime rirenditjeje: një në kërkimin bazë hibrid dhe një
pas integrimit të kandidatëve të grafit. Koha e përgjithshme e përzgjedhjes
përfshin të dy kalimet; gjurma e detajuar e kohës regjistron vetëm kalimin e
fundit. Prandaj koha e këtij kalimi nuk duhet interpretuar si kostoja e plotë
e rirenditjes për D.

## Gjetja e propozuar

Vendosja fizike e ndarë funksionoi për të 320 kërkesat. Dy kërkesa të
mbivendosura e rritën afërsisht dyfish kohën individuale të përgjigjes, por
nuk e rritën ndjeshëm numrin e kërkesave të përfunduara në minutë. Rezultati
është në përputhje me kufizimin e paralelizmit të Ollama në një inferencë dhe
me rirenditjen intensive në CPU. Teksti i përgjigjeve dhe gjurmët e evidencës
ishin identike në 160 çiftet sekuenciale–konkurrente të pyetjes dhe
konfigurimit. Ky eksperiment demonstron funksionimin e prototipit ndërmjet dy
nyjeve, por nuk izolon një efekt shkakor të rrjetit mbi latencën.

Sonda ICMP para ekzekutimit regjistroi katër përgjigje, asnjë humbje pakete dhe
RTT mesatare prej 2 ms. Diferenca ndërmjet kohës së kërkesës HTTP te Ollama dhe
kohës së raportuar nga Ollama ishte rreth 0.01–0.03 s sipas konfigurimit; ajo
përfshin edhe trajtimin HTTP dhe radhitjen, prandaj nuk është matje e pastër e
vonesës Ethernet.

## Kufizimi i mostrave të burimeve

Regjistrimi i burimeve në ThinkPad mbulon gjithë ekzekutimin. Skedari i Dell
përfundon më 21 dhjetor 2026 në 17:11 UTC, ndërsa kërkesat vazhdojnë deri në
22:35 UTC. Prandaj statistikat CPU, RAM, GPU dhe VRAM të Dell mund të përdoren
vetëm për pjesën fillestare; nuk duhet të paraqiten si matje të të gjithë
eksperimentit. Tabelat e kohës dhe të kapacitetit bazohen në të gjitha 320
kërkesat dhe nuk preken nga ky kufizim.

Burimet: [të dhënat e performancës](performance.csv),
[kohët e komponentëve](component_timings.csv),
[përmbledhja dhe mbulimi i mostrave](summary.json),
[sonda e rrjetit](../network.json).
