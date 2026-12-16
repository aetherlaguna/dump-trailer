# Padrão de modelos do Dirt Town

Referência verificada no Dirt Town 0.2.0, Steam build 27366926, identificador `25c710534b58`. Use as convenções da classe que o mod vai ocupar. O formato do pacote e a versão da malha são identificadores distintos.

## Arquivos e coordenadas

| Nome | Função |
| --- | --- |
| `mod.toml` | Manifesto nativo `format = 2`. Cada `[[item]]` associa um identificador ao seu TOML. |
| `<item>.toml` | Configura o modelo, os corpos, os eixos, as juntas e os controles. |
| `<item>.mesh` | Malha binária DIGM com peças, pivôs, normais e cores por vértice. O DIGM v4 armazena grupos de pintura. |
| `<item>_rig.toml` | Liga as peças visuais à simulação. `[[road_wheel]]` liga uma roda por índice e `[[rigid_axle]]` vincula uma viga a um par de rodas. |
| `<item>.walk.toml` | Superfícies de caminhada vinculadas ao hash da malha. Gere novamente após alterações geométricas. |
| `<id-do-item>.jpg` | Imagem do item na estação. |

Use metros. No DIGM, `+X` aponta para a esquerda da máquina, `+Y` para cima e `+Z` para a frente. O modelo deve ter normais voltadas para fora. Posicione cada pivô no ponto físico de rotação.

## Nomes de peças

| Nome | Peça ou função |
| --- | --- |
| `body` | Corpo principal em várias máquinas originais. |
| `frame` | Chassi do reboque original. |
| `jack_leg` | Pé de apoio do reboque. |
| `wheel_fl`, `wheel_fr` | Roda dianteira esquerda e direita. |
| `wheel_ml`, `wheel_mr` | Roda intermediária esquerda e direita, quando há três eixos. |
| `wheel_rl`, `wheel_rr` | Roda traseira esquerda e direita. |
| `bed`, `tailgate` | Caçamba e tampa no nosso basculante. O `tipper.mesh` original de caminhão usa `tipper`, `tailgate`, `tailgate_lip` e `chain_link`. |
| `axle_front`, `axle_rear` | Nomes escolhidos para as vigas do protótipo nativo, ligados pelo rig. |
| `cab_seat` | Marcador de assento comum nos veículos originais. |

Confirme nomes por classe com `dt_mesh.py info`. No formato nativo, as referências em `[[body]].part` e no rig devem corresponder aos nomes da malha. Na substituição do basculante original, o gerador mantém os nomes das rodas e os pivôs compatíveis com a configuração de fábrica.

## Materiais DIGM

| Índice | Nome ou efeito |
| --- | --- |
| 0 | Pintura editável |
| 1 | Acabamento |
| 2 | Borracha |
| 3 | Aço |
| 4 | Superfície escura |
| 5 | Vidro ou volume de cabine |
| 6 | Luz |
| 7 | Giroflex |
| 8 | Casca de árvore |
| 9 | Folhagem |
| 10 | Cor gravada nos vértices |
| 11 | Espelho |

O DIGM padrão usa RGB por vértice, materiais e iluminação do jogo. Para adaptar um modelo externo, traduza a cor base e o desgaste para cores por vértice. Represente os relevos que afetam a silhueta na malha. O GD4-20HS do FS25 usa normal maps e máscaras DDS no metal pintado. Neste projeto, a paleta do I3D orienta a pintura laranja e a estrutura escura, com desgaste e faixas aplicados em geometria própria.

## Classe e teste

O jogo registrou o item nativo do AppData como veículo ao adicionar assento, motor e transmissão. O basculante original é registrado por `machines/trailers.toml`, usa a identidade `trailer` e carrega o engate e a hidráulica de `machines/tipping_trailer.toml`. O pacote do Mod Loader redireciona somente `[mesh].file`. No teste local, a receita do mapa solicitou a criação do anexo com o identificador original trailer. O jogo carregou o mapa e recusou especificamente o reboque com a mensagem: site: 'trailer' is a trailer, not in this build; left out. A validação da malha e do TOML não elimina essa restrição da build. Um reboque independente e engatável precisa de suporte à criação dessa classe.

Inspecione o modelo com `py -B dt_mesh.py info caminho.mesh` e valide um pacote nativo com `py -B dt_check.py caminho-do-pacote`. Em jogo, confirme a entrega pela estação e teste engate, rodas, caçamba e tampa. O verificador offline não reproduz esses comportamentos.

[Referência do formato DIGM](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/MODELS.md) · [Pacotes nativos](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/OFFICIAL_MODS.md) · [Formato do Mod Loader](https://github.com/veilednet/DirtTownModLoader/blob/main/docs/MOD_FORMAT.md)
