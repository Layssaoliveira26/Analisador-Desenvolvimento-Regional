# Dashboard de Empresas (Dash + Plotly)

Este projeto cria um **dashboard interativo** a partir de uma planilha ODS de empresas (como a que você enviou).

## Como usar
1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```
2. Coloque sua planilha `.ods` na **mesma pasta** deste projeto com o nome:
   `Planilha de Organização da Pesquisa BPI - Bolsa FUNCAP.ods`
   
   > Ou então rode passando o caminho do arquivo:
   ```bash
   python app.py --file "caminho/para/sua_planilha.ods"
   ```
3. Inicie o servidor local:
   ```bash
   python app.py
   ```
4. Abra no navegador: http://127.0.0.1:8050

## Filtros e componentes
- **Filtros**: Setor, Porte e busca por Nome.
- **Métricas**: total de empresas, nº de setores, distribuição por porte.
- **Gráficos**: barras por setor, pizza por porte, barras por faixa de faturamento.
- **Tabela**: filtrável/ordenável com até todas as colunas disponíveis.

## Personalização
- Edite o layout, títulos e colunas analisadas em `app.py`.
- Para adicionar mais gráficos, crie novos componentes `dcc.Graph` e inclua no callback.

## Dúvidas
Se precisar adaptar para outra estrutura de planilha, ajuste a função `read_first_business_sheet`.
