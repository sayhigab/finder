# Comparar experimentos do Finder no MLflow local

[English](MLFLOW.md)

O Finder exporta os resultados agregados de uma auditoria para um banco
**SQLite local**, permitindo comparar experimentos sem treinar ou executar o
modelo novamente. A integração opcional utiliza o
[cliente de rastreamento do MLflow](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/).

## Teste agora

Na raiz do repositório e com o ambiente virtual ativado:

```bash
python -m pip install -e ".[demo,mlflow]"
python -m finder_audit demo --output runs/tracking-demo
python -m finder_audit export-mlflow --run runs/tracking-demo --store runs/local-mlflow
```

O banco `runs/local-mlflow/finder.db` contém duas execuções, dos classificadores
sintéticos `raw_pixels` e `foreground_control`. Exporte outras auditorias ou
demonstrações concluídas para a mesma pasta de armazenamento. Repetir a
exportação de uma execução intacta e concluída não cria duplicatas em uso
sequencial; não execute exportações simultâneas para o mesmo banco. Se houver
uma exportação anterior conflitante ou incompleta, revise o banco ou use outro.

## Abra a interface para comparar

No Windows PowerShell:

```powershell
$env:MLFLOW_DISABLE_TELEMETRY = "true"
mlflow server --backend-store-uri sqlite:///runs/local-mlflow/finder.db --host 127.0.0.1 --port 5000
```

Em macOS/Linux:

```bash
MLFLOW_DISABLE_TELEMETRY=true mlflow server --backend-store-uri sqlite:///runs/local-mlflow/finder.db --host 127.0.0.1 --port 5000
```

Abra http://127.0.0.1:5000 e escolha o experimento **Finder audits**.
Use Ctrl+C para encerrar. Não exponha o servidor ou banco publicamente.

## O que é exportado

- Acurácia, macro F1, queda de acurácia pareada, taxa de alteração da predição
  e número de amostras.
- Queda de probabilidade da classe verdadeira e suporte, quando disponíveis.
- Somente métricas de todo o teste e grupos agregados de câmeras conhecidas/
  desconhecidas. Não são copiados identificadores individuais, classes, fotos,
  caminhos, predições individuais ou arquivos de relatórios.
- Identificador da execução, SHA-256 da auditoria/configuração, hashes disponíveis
  dos arquivos de manifesto e modelo, código do adaptador e commit Git.

A exportação exige uma execução FINISHED e verifica os hashes da configuração
e da auditoria. A checagem detecta alterações acidentais, mas não é uma
assinatura digital ou prova de procedência. Não interprete avaliações com
dados sobrepostos como independentes. O banco pode conter metadados locais
do MLflow, portanto não o compartilhe indiscriminadamente.

O exportador usa SQLite explicitamente, ignorando a URI remota configurada
no ambiente. A [telemetria do MLflow](https://mlflow.org/docs/latest/community/usage-tracking/)
é desativada no processo e também nos comandos da interface acima. Nenhum
artefato da auditoria original é enviado.
