# Triagem de metadados de mídias científicas por DOI

O script offline `experiments/datacite_media_leads.py` ajuda a priorizar a revisão manual. Ele recebe respostas JSON públicas que o pesquisador salvou da [API DataCite](https://api.datacite.org/dois). Não acessa rede nem baixa imagens, vídeos ou outros arquivos.

Exemplo de consulta por espécie: `"Acanthurus bahianus" AND (types.resourceTypeGeneral:Image OR types.resourceTypeGeneral:Audiovisual)`. Solicitar `page[size]=100`; se o total exceder o número retornado, coletar as páginas restantes antes de interpretar cobertura. A saída informa completude de cada resposta e seu SHA-256.

```sh
python -m experiments.datacite_media_leads bahianus.json chirurgus.json coeruleus.json --output triagem.json
```

A rotina normaliza DOIs, agrupa somente relações explícitas HasVersion / IsVersionOf / IsIdenticalTo entre registros presentes e propaga conflitos de tipo ou direitos entre respostas. Relações IsPartOf não unem figuras com seu artigo. DOIs relacionados ausentes/inválidos permanecem sinalizados; nenhuma versão faltante é inventada. Licença candidata exige identificador e URI coerentes de CC BY 4.0 ou CC0 1.0; acesso aberto, rótulo textual ou declaração conflitante não bastam. Estes grupos representam registros, não arquivos, fotos, indivíduos, validação de direitos ou identidade. Revisar original, crédito, mídia focal, identidade, modalidade e evento antes de qualquer aquisição elegível.

## Execução real — Acanthurus, 31/12/2026 UTC

- Busca de Image/Audiovisual em três espécies: 24, 12 e 14 registros retornados (todas as respostas completas). 34 DOIs únicos, 19 componentes de metadados, 12 componentes com sinal de licença candidato. Dois registros Zenodo apresentavam ligação IsVersionOf com identificador vazio, preservados separadamente. Nenhum dos componentes foi promovido automaticamente. Um caso positivo de fonte foi [Marceniuk et al.](ACANTHURUS_BR_DATACITE_VOUCHER_20261231.pt-BR.md), cujo painel continua fora da galeria.
- Busca alternativa Dataset/Collection, excluindo prefixo 10.15468 para reduzir exportações GBIF redundantes: 10, 3, 5 registros retornados; 15 DOIs únicos em nove componentes. Nenhum foi classificado como tipo de mídia. Isso não assegura inexistência de arquivos multimídia em conjuntos.
- Dataset `10.6084/m9.figshare.28621121` e sua versão apresentam coordenadas de marcos de mordida, não fotografias (descrição DataCite); artigo PNAS 10.1073/pnas.2418982122, previamente excluído na triagem PMC por CC BY-NC-ND, não herda licença CC BY do conjunto de números. Conteúdo audiovisual curado `10.6084/m9.figshare.4909997` descreve um peixe *A. coeruleus* em Curaçao em interação de limpeza; não conta como evento brasileiro. Registro `10.6084/m9.figshare.11313737` aponta ao caso anômalo de Brito et al. já auditado; licença candidata por metadados, mas consulta da API Figshare retornou 403, direitos do arquivo não confirmados e mídia não adquirida.
- Não interpretar a inclusão de `10.5281/zenodo.5421317`/versão como autorização: a fonte original já audita restrição NC e crédito de terceiro. Não baixar a imagem por licença de agregador quando a fonte tem conflito.

Os resultados distinguem metadados de evidência biológica. A rotina não substitui as verificações; reduz revisões repetidas de versões e facilita repetir a descoberta em outro gênero. Nesta execução, zero fotos/modelos adicionados, zero novos grupos independentes certificados.
