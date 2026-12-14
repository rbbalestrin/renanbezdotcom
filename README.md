# Renan Bez · Biblioteca voxel

O portfólio usa Waku, React, React Three Fiber, Three.js e páginas MDX. A cena permanece montada durante a navegação. O carregamento mostra um WebP até o primeiro quadro 3D. Os cinco links continuam disponíveis se WebGL falhar.

## Executar

Use Node 24 ou posterior, pnpm e os comandos abaixo.

```sh
pnpm install --frozen-lockfile
pnpm dev
```

Para verificar a versão de produção e gerar o HTML portátil, execute

```sh
pnpm typecheck
pnpm build
pnpm test
node studio/preview.mjs
```

O arquivo `renan-bez.html` inclui o modelo, os decodificadores, o CSS e os painéis. Pode ser aberto diretamente no navegador. A navegação interna dessa cópia usa fragmentos de URL. O site usa as rotas do Waku. Somente os links externos e a consulta de clima precisam de internet durante a prévia.

Para testar o navegador com Playwright, execute `pnpm exec playwright install chromium` e `pnpm test:browser`. O teste abre um servidor local e precisa de permissão para iniciar o Chromium.

## Interações

| Objeto | Ação |
| --- | --- |
| Leitor e poltrona | Abre About |
| Robô | Abre Work |
| Bancada com Hario V60 | Abre Uses |
| Carta | Abre Substack |
| Projetor | Abre Letterboxd |
| Estante da esquerda | Revela a página de livros |
| Shih Tzu | Acorda, se espreguiça e abana a cauda |
| Lareira | Aumenta a chama |

Clique em Renan Bez ou use Tab para acessar os cinco links e o controle de som. O Shih Tzu reage apenas ao clique ou toque. Os destinos ficam em `src/components/places.ts`. A bancada e o link no About abrem `uses.renanbez.com`. A Vercel redireciona os links antigos de `/uses` para esse endereço. Passe o cursor sobre um link ou use Tab para destacar o seu objeto. Na tela de toque, um toque no objeto identifica o link e o segundo abre o destino. Os links de texto abrem diretamente.

A câmera orbita até 4° em cada eixo com amortecimento exponencial, seguindo a posição do mouse na janela inteira. Os rótulos ficam acima dos objetos por projeção de pontos 3D. O robô permanece no tapete, com os olhos e a chave de corda animados. Com movimento reduzido a câmera permanece centralizada. A referência de interação foi o [craftz.dog](https://github.com/craftzdog/craftzdog-homepage/tree/main/src/features/diorama).

O som é opcional. A janela segue o horário de Brasília com uma transição aproximada de dia e noite. A consulta de precipitação usa coordenadas fixas no sul do Brasil na [Open-Meteo](https://open-meteo.com/) a cada 15 minutos. Se a consulta falhar, a cena permanece sem chuva. A animação contínua pausa quando o painel está aberto, a página fica oculta ou o navegador solicita menos movimento.

## Blender e animação

Abra `studio/library-animated.blend` e pressione Espaço para assistir ao ciclo de 12 segundos a 12 fps. Os movimentos interativos e efeitos de partículas são calculados em `src/components/library.ts`. O GLB contém as peças em repouso, sem clipes gravados.

`studio/library-29.blend` preserva a base anterior. O comando `pnpm model` executa a transformação em `studio/web.py`, gera a textura de iluminação no Cycles, exporta o modelo Draco e o WebP e cria a versão animada com `studio/animate.py`. Foi testado com Blender 5.3 e cwebp no PATH. O comando substitui os arquivos derivados, incluindo a versão animada. Salve edições manuais em uma cópia antes de regenerar.

O teste do modelo decodifica o GLB, verifica os oito alvos e seis rótulos em nove posições da câmera, simula as animações e valida as rotas de produção.

Para conferir a cena editável, execute `blender -b studio/library-animated.blend --python-exit-code 1 -P tests/blender.py`. O teste percorre os 144 quadros, verifica a posição do robô e do V60 e confere se os óculos acompanham o rosto e se as duas mãos mantêm contato com os pulsos e a capa sem atravessar os apoios ou a folha em movimento.

## Cabelo do leitor

Abra `cabelos-01-13.html` para comparar os cortes. Clique em um dos dois retratos e escolha uma miniatura ou use as setas. O corte 06, com franja irregular, é o padrão do site e de `studio/library-animated.blend`. O comando `pnpm model` usa esse corte por padrão.

Para renderizar as 13 prévias, execute

```sh
PORTRAITS="$PWD" blender -b --factory-startup --python-exit-code 1 -P studio/web.py
```

Use `FIRST_HAIR=4 LAST_HAIR=13` antes de `PORTRAITS` para limitar a renderização aos dez cortes novos.

Para trocar o corte no modelo principal e no HTML, use o número desejado em `HAIR` e gere os arquivos novamente.

```sh
HAIR=6 pnpm model
pnpm build
pnpm test
node studio/preview.mjs
```

## Estudos da janela

Os conceitos em `janelas.png` e `biblioteca-livro.jpg` ficam separados do modelo do site. Para renderizar os estudos a partir de `studio/library-live.blend`, execute na raiz do projeto

```sh
STUDIES="$PWD" blender -b --factory-startup --python-exit-code 1 -P studio/window-studies.py
STUDIES="$PWD" BOOK_STUDY=1 blender -b --factory-startup --python-exit-code 1 -P studio/window-studies.py
```

O primeiro comando gera três imagens individuais. O segundo renderiza o livro com a vila. Troque 1 por 2 para a serra ou 3 para o vitral. Os PNGs saem com fundo transparente.

## Costuras do modelo

Na exportação, `shade_joints` mantém iluminação indireta nas faces que ficam escondidas em repouso e reaparecem durante o movimento. A textura é corrigida antes da compressão. A respiração mantém o topo da camisa sob as mangas, com uma verificação dos dois ombros em `tests/model.mjs`. Em `ombros.jpg` a coluna esquerda mostra a versão anterior e a direita, a corrigida.
