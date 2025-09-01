# -*- coding: utf-8 -*-
"""
Dashboard interativo com Dash + Plotly para análise de empresas.
Lê uma planilha ODS, aplica filtros e mostra métricas, gráficos e tabela.
"""

import argparse
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
from dash import Dash, html, dcc, dash_table, Input, Output

# ===================== Leitura dos dados ===================== #
def read_first_business_sheet(path: Path) -> pd.DataFrame:
    """
    Lê a planilha ODS e retorna um DataFrame apenas com as colunas de interesse.
    """
    dfs = pd.read_excel(path, sheet_name=None, engine="odf")

    # Tenta encontrar a primeira aba que tenha colunas Nome ou Setor
    target_name = None
    for sheet_name, df in dfs.items():
        if not df.empty:
            first_row = df.iloc[0].astype(str).str.strip().tolist()
            if ("Nome" in first_row) or ("Setor" in first_row):
                target_name = sheet_name
                break

    # Se não encontrar, pega a primeira aba não vazia
    if target_name is None:
        for sheet_name, df in dfs.items():
            if not df.empty:
                target_name = sheet_name
                break

    df_raw = dfs[target_name].copy()
    df_raw.columns = df_raw.iloc[0].astype(str).str.strip()  # Primeira linha vira cabeçalho
    df = df_raw.iloc[1:].reset_index(drop=True)

    # Mantém apenas colunas de interesse
    wanted = ["Nome", "Setor", "CNAE", "Faturamento(Anual)", "Porte", "Cidade", "Número de Funcionários", "Endereço"]
    df = df[[c for c in wanted if c in df.columns]].copy()

    # Limpeza de espaços
    for c in df.columns:
        df[c] = df[c].astype(str).str.strip()

    # Remove linhas sem nome
    if "Nome" in df.columns:
        df = df[df["Nome"].str.len() > 0]

    return df


# ===================== Filtro dos dados ===================== #
def filter_df(df: pd.DataFrame, cidade, setor, porte, termo):
    """
    Aplica os filtros de setor, porte e busca por nome.
    """
    out = df.copy()
    if cidade and cidade != "Todos":
        out = out[out["Cidade"] == cidade]
    if setor and setor != "Todos":
        out = out[out["Setor"] == setor]
    if porte and porte != "Todos":
        out = out[out["Porte"] == porte]
    if termo:
        termo_lower = termo.lower()
        out = out[out["Nome"].str.lower().str.contains(termo_lower, na=False)]
    return out


# ===================== Criação do app ===================== #
def create_app(df: pd.DataFrame) -> Dash:
    app = Dash(__name__)
    server = app.server
    app.title = "Dashboard de Empresas"

    # Opções para filtros
    cidades = ["Todos"] + sorted(df["Cidade"].dropna().unique()) if "Cidade" in df.columns else ["Todos"]
    setores = ["Todos"] + sorted(df["Setor"].dropna().unique()) if "Setor" in df.columns else ["Todos"]
    portes = ["Todos"] + sorted(df["Porte"].dropna().unique()) if "Porte" in df.columns else ["Todos"]

    app.layout = html.Div(className="container", children=[
        html.H1("Panorama de Empresas — Quixadá, Sobral e Juazeiro do Norte"),

        # Filtros
        html.Div(className="filters", children=[
            html.Div([
                html.Label("Cidade"), 
                dcc.Dropdown(options=[{"label": c, "value": c} for c in cidades], value="Todos", id="filtro-cidade", clearable=False)
            ]),
            html.Div([
                html.Label("Setor"),
                dcc.Dropdown(options=[{"label": s, "value": s} for s in setores], value="Todos", id="filtro-setor", clearable=False)
            ]),
            html.Div([
                html.Label("Porte"),
                dcc.Dropdown(options=[{"label": p, "value": p} for p in portes], value="Todos", id="filtro-porte", clearable=False)
            ]),
            html.Div([
                html.Label("Buscar por nome"),
                html.Div([
                    dcc.Input(id="filtro-termo", type="text", placeholder="Digite o nome da Empresa...",  debounce=True, style={"width":"100%"}),
                    html.Img(id="search-icon", src="./assets/search.png")
                ], id="teste")
                
            ]),
        ]),

        # Cards de métricas
        html.Div(id="metrics-cards", className="metrics"),

        # Gráficos
        html.Div(className="charts", children=[
            dcc.Graph(id="graf-setor"),
            dcc.Graph(id="graf-porte"),
            dcc.Graph(id="graf-faturamento"),
        ]),

        # Tabela
        html.H2("Tabela de Empresas (filtrável e ordenável)"),
        dash_table.DataTable(
            id="tabela",
            columns=[{"name": c, "id": c} for c in df.columns],
            data=df.to_dict("records"),
            filter_action="native",
            sort_action="native",
            page_size=12,
            style_table={"overflowX": "auto"},
            style_cell={"fontFamily": "Arial", "fontSize": "14px", "padding": "8px"},
            style_header={"fontWeight": "bold", "backgroundColor": "#fafafa"},
            style_data_conditional=[
                {"if": {"state": "active"}, "backgroundColor": "#f2f2ff"},
                {"if": {"state": "selected"}, "backgroundColor": "#eaeaff"},
            ],
        )
    ])

    # Callback de atualização
    @app.callback(
        Output("metrics-cards", "children"),
        Output("graf-setor", "figure"),
        Output("graf-porte", "figure"),
        Output("graf-faturamento", "figure"),
        Output("tabela", "data"),
        Input("filtro-cidade", "value"),
        Input("filtro-setor", "value"),
        Input("filtro-porte", "value"),
        Input("filtro-termo", "value"),
    )
    def update_dashboard(cidade, setor, porte, termo):
        print(df.columns.tolist())
        dff = filter_df(df, cidade, setor, porte, termo)

        # Métricas
        total_empresas = len(dff)
        n_setores = dff["Setor"].nunique() if "Setor" in dff.columns else 0
        porte_dist = dff["Porte"].value_counts() if "Porte" in dff.columns else pd.Series(dtype=int)

        metrics = [
            html.Div(className="card", children=[html.Div("Total de empresas", className="card-label"), html.Div(str(total_empresas), className="card-value")]),
            html.Div(className="card", children=[html.Div("Nº de setores", className="card-label"), html.Div(str(n_setores), className="card-value")]),
            html.Div(className="card", children=[html.Div("Distribuição por porte", className="card-label"), html.Div(" • ".join([f"{k}: {v}" for k,v in porte_dist.items()]) if not porte_dist.empty else "—", className="card-text")]),
        ]

        # Gráfico por setor
        fig_setor = px.bar(title="Distribuição por Setor (sem dados)")
        if "Setor" in dff.columns and not dff["Setor"].dropna().empty:
            vc_setor = dff["Setor"].value_counts().head(12).sort_values(ascending=True)
            fig_setor = px.bar(vc_setor, orientation="h", labels={"value": "Quantidade", "index": "Setor"}, title="Distribuição por Setor (Top 12)")

        # Gráfico por porte
        fig_porte = px.pie(title="Participação por Porte (sem dados)")
        if "Porte" in dff.columns and not dff["Porte"].dropna().empty:
            vc_porte = dff["Porte"].value_counts()
            fig_porte = px.pie(values=vc_porte.values, names=vc_porte.index, title="Participação por Porte")

        # Gráfico por faturamento
        # esse strip é como um trim, o replace está transformando strings vazias em valores nulos, o notna retorna true para valores não nulos e o any verifica se tem pelo menos um valor válido
        # Filtro para remover strings como "Desconhecido" ou vazias
        if "Faturamento(Anual)" in dff.columns:
            faturamento_validos = dff["Faturamento(Anual)"].astype(str).str.strip().replace("", np.nan)
            faturamento_validos = faturamento_validos[~faturamento_validos.str.lower().isin(["desconhecido"])]
        else:
            faturamento_validos = pd.Series(dtype=str)


        if not faturamento_validos.empty:
            faturamento_counts = (
                faturamento_validos
                .value_counts()
                .reset_index()
            )
            faturamento_counts.columns = ["Faixa de Faturamento(Anual)", "Quantidade"]
            
            fig_fat = px.bar(
                faturamento_counts,
                x="Faixa de Faturamento(Anual)",
                y="Quantidade",
                title="Distribuição por Faixa de Faturamento"
            )
        else:
            fig_fat = px.bar(title="Distribuição por Faixa de Faturamento (sem dados)")
        
        return metrics, fig_setor, fig_porte, fig_fat, dff.to_dict("records")

    return app


# ===================== Execução ===================== #
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=str, help="Caminho para a planilha ODS")
    args = parser.parse_args()

    path = Path(args.file) if args.file else Path(__file__).resolve().parent / "Planilha de Organização da Pesquisa BPI - Bolsa FUNCAP.ods"
    if not path.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {path}")

    df = read_first_business_sheet(path)
    app = create_app(df)
    return app


# Cria a instância global (Render/Heroku vão usar isso)
app = main()
server = app.server

# Só roda com python app.py (localmente)
if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=True)
