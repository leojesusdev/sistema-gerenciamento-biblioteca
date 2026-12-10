"""
Projeto Integrado - Sistema de Gerenciamento de Biblioteca (versão web)
Flask + SQLite (biblioteca padrão do Python).

Mesmas regras do programa de console:
- Cadastro de livros e de usuários (CPF no formato 000.000.000-00,
  com validação dos dígitos verificadores).
- Empréstimo só com livro disponível e usuário cadastrado.
- Devolução repõe 1 cópia e encerra o empréstimo.
- Exclusão bloqueada quando há empréstimo ativo.
- Consulta por título, autor ou ano.

Banco de dados: SQLite. Na Vercel o sistema de arquivos é
somente leitura, exceto /tmp, por isso o banco fica em /tmp
quando a variável VERCEL está definida. Os dados são de
demonstração e podem ser apagados entre execuções na Vercel.
Localmente o banco fica em biblioteca.db, na pasta do projeto.
"""

import os
import sqlite3
from datetime import date

from flask import Flask, flash, g, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "biblioteca-projeto-integrado")

# Na Vercel, só /tmp pode ser escrito. Localmente, usa o arquivo ao lado do app.
if os.environ.get("VERCEL"):
    DB_PATH = "/tmp/biblioteca.db"
else:
    DB_PATH = os.path.join(os.path.dirname(__file__), "biblioteca.db")


# ----------------------------------------------------------------------
# CPF
# ----------------------------------------------------------------------
def validar_e_formatar_cpf(cpf):
    """Valida um CPF e devolve no formato 000.000.000-00."""
    digitos = "".join(c for c in str(cpf).strip() if c.isdigit())
    if len(digitos) != 11:
        raise ValueError("CPF inválido: deve ter 11 dígitos, no formato 000.000.000-00.")
    if len(set(digitos)) == 1:
        raise ValueError("CPF inválido.")
    soma = sum(int(digitos[i]) * (10 - i) for i in range(9))
    resto = soma % 11
    digito1 = 0 if resto < 2 else 11 - resto
    if digito1 != int(digitos[9]):
        raise ValueError("CPF inválido: dígitos verificadores não conferem.")
    soma = sum(int(digitos[i]) * (11 - i) for i in range(10))
    resto = soma % 11
    digito2 = 0 if resto < 2 else 11 - resto
    if digito2 != int(digitos[10]):
        raise ValueError("CPF inválido: dígitos verificadores não conferem.")
    return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"


# ----------------------------------------------------------------------
# Banco de dados
# ----------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def fechar_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS livros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            ano_publicacao INTEGER NOT NULL,
            total_copias INTEGER NOT NULL,
            copias_disponiveis INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT NOT NULL,
            contato TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS emprestimos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            livro_id INTEGER NOT NULL REFERENCES livros(id),
            usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
            data_emprestimo TEXT NOT NULL,
            data_devolucao TEXT
        );
        """
    )
    db.commit()


@app.before_request
def garantir_banco():
    init_db()


# ----------------------------------------------------------------------
# Páginas
# ----------------------------------------------------------------------
@app.route("/")
def index():
    db = get_db()
    total_livros = db.execute("SELECT COUNT(*) FROM livros").fetchone()[0]
    disponiveis = db.execute(
        "SELECT COUNT(*) FROM livros WHERE copias_disponiveis > 0"
    ).fetchone()[0]
    total_usuarios = db.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
    ativos = db.execute(
        "SELECT COUNT(*) FROM emprestimos WHERE data_devolucao IS NULL"
    ).fetchone()[0]
    livros = db.execute(
        "SELECT * FROM livros ORDER BY titulo LIMIT 10"
    ).fetchall()
    emprestimos = db.execute(
        """
        SELECT e.id, l.titulo, u.nome, e.data_emprestimo
        FROM emprestimos e
        JOIN livros l ON l.id = e.livro_id
        JOIN usuarios u ON u.id = e.usuario_id
        WHERE e.data_devolucao IS NULL
        ORDER BY e.data_emprestimo DESC LIMIT 10
        """
    ).fetchall()
    return render_template(
        "index.html",
        total_livros=total_livros,
        disponiveis=disponiveis,
        total_usuarios=total_usuarios,
        ativos=ativos,
        livros=livros,
        emprestimos=emprestimos,
    )


@app.route("/livros", methods=["GET", "POST"])
def livros():
    db = get_db()
    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        autor = request.form.get("autor", "").strip()
        try:
            ano = int(request.form.get("ano_publicacao", ""))
            copias = int(request.form.get("total_copias", ""))
            if not titulo or not autor:
                raise ValueError("Título e autor são obrigatórios.")
            if copias < 0:
                raise ValueError("O número de cópias não pode ser negativo.")
            if ano < 0 or ano > date.today().year:
                raise ValueError("Ano de publicação inválido.")
            db.execute(
                "INSERT INTO livros (titulo, autor, ano_publicacao, total_copias, copias_disponiveis)"
                " VALUES (?, ?, ?, ?, ?)",
                (titulo, autor, ano, copias, copias),
            )
            db.commit()
            flash("Livro cadastrado com sucesso.", "ok")
        except (ValueError, TypeError) as erro:
            flash(f"Erro: {erro}", "erro")
        return redirect(url_for("livros"))

    titulo = request.args.get("titulo", "").strip()
    autor = request.args.get("autor", "").strip()
    ano = request.args.get("ano", "").strip()
    sql = "SELECT * FROM livros WHERE 1=1"
    params = []
    if titulo:
        sql += " AND titulo LIKE ?"
        params.append(f"%{titulo}%")
    if autor:
        sql += " AND autor LIKE ?"
        params.append(f"%{autor}%")
    if ano:
        try:
            sql += " AND ano_publicacao = ?"
            params.append(int(ano))
        except ValueError:
            flash("Erro: o ano deve ser um número.", "erro")
    sql += " ORDER BY titulo"
    lista = db.execute(sql, params).fetchall()
    return render_template("livros.html", livros=lista)


@app.post("/livros/<int:livro_id>/excluir")
def excluir_livro(livro_id):
    db = get_db()
    ativo = db.execute(
        "SELECT COUNT(*) FROM emprestimos WHERE livro_id = ? AND data_devolucao IS NULL",
        (livro_id,),
    ).fetchone()[0]
    if ativo:
        flash("Erro: não é possível excluir um livro emprestado no momento.", "erro")
    else:
        db.execute("DELETE FROM livros WHERE id = ?", (livro_id,))
        db.commit()
        flash("Livro excluído com sucesso.", "ok")
    return redirect(url_for("livros"))


@app.route("/usuarios", methods=["GET", "POST"])
def usuarios():
    db = get_db()
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        cpf = request.form.get("cpf", "").strip()
        contato = request.form.get("contato", "").strip()
        try:
            if not nome:
                raise ValueError("O nome do usuário não pode ser vazio.")
            cpf_formatado = validar_e_formatar_cpf(cpf)
            db.execute(
                "INSERT INTO usuarios (nome, cpf, contato) VALUES (?, ?, ?)",
                (nome, cpf_formatado, contato),
            )
            db.commit()
            flash("Usuário cadastrado com sucesso.", "ok")
        except ValueError as erro:
            flash(f"Erro: {erro}", "erro")
        return redirect(url_for("usuarios"))

    lista = db.execute("SELECT * FROM usuarios ORDER BY nome").fetchall()
    return render_template("usuarios.html", usuarios=lista)


@app.post("/usuarios/<int:usuario_id>/excluir")
def excluir_usuario(usuario_id):
    db = get_db()
    ativo = db.execute(
        "SELECT COUNT(*) FROM emprestimos WHERE usuario_id = ? AND data_devolucao IS NULL",
        (usuario_id,),
    ).fetchone()[0]
    if ativo:
        flash("Erro: não é possível excluir um usuário com empréstimo ativo.", "erro")
    else:
        db.execute("DELETE FROM usuarios WHERE id = ?", (usuario_id,))
        db.commit()
        flash("Usuário excluído com sucesso.", "ok")
    return redirect(url_for("usuarios"))


@app.route("/emprestimos", methods=["GET", "POST"])
def emprestimos():
    db = get_db()
    if request.method == "POST":
        try:
            livro_id = int(request.form.get("livro_id", ""))
            usuario_id = int(request.form.get("usuario_id", ""))
            livro = db.execute("SELECT * FROM livros WHERE id = ?", (livro_id,)).fetchone()
            if livro is None:
                raise ValueError("Livro não encontrado.")
            usuario = db.execute(
                "SELECT * FROM usuarios WHERE id = ?", (usuario_id,)
            ).fetchone()
            if usuario is None:
                raise ValueError("Usuário não encontrado.")
            if livro["copias_disponiveis"] <= 0:
                raise ValueError(f"Livro '{livro['titulo']}' indisponível no momento.")
            db.execute(
                "UPDATE livros SET copias_disponiveis = copias_disponiveis - 1 WHERE id = ?",
                (livro_id,),
            )
            db.execute(
                "INSERT INTO emprestimos (livro_id, usuario_id, data_emprestimo)"
                " VALUES (?, ?, ?)",
                (livro_id, usuario_id, date.today().isoformat()),
            )
            db.commit()
            flash("Empréstimo realizado com sucesso.", "ok")
        except (ValueError, TypeError) as erro:
            flash(f"Erro: {erro}", "erro")
        return redirect(url_for("emprestimos"))

    livros = db.execute(
        "SELECT * FROM livros WHERE copias_disponiveis > 0 ORDER BY titulo"
    ).fetchall()
    usuarios = db.execute("SELECT * FROM usuarios ORDER BY nome").fetchall()
    ativos = db.execute(
        """
        SELECT e.id, l.titulo, u.nome, e.data_emprestimo
        FROM emprestimos e
        JOIN livros l ON l.id = e.livro_id
        JOIN usuarios u ON u.id = e.usuario_id
        WHERE e.data_devolucao IS NULL
        ORDER BY e.data_emprestimo DESC
        """
    ).fetchall()
    return render_template(
        "emprestimos.html", livros=livros, usuarios=usuarios, emprestimos=ativos
    )


@app.post("/emprestimos/<int:emprestimo_id>/devolver")
def devolver_emprestimo(emprestimo_id):
    db = get_db()
    emprestimo = db.execute(
        "SELECT * FROM emprestimos WHERE id = ?", (emprestimo_id,)
    ).fetchone()
    if emprestimo is None:
        flash("Erro: empréstimo não encontrado.", "erro")
    elif emprestimo["data_devolucao"] is not None:
        flash("Erro: este empréstimo já foi devolvido.", "erro")
    else:
        db.execute(
            "UPDATE emprestimos SET data_devolucao = ? WHERE id = ?",
            (date.today().isoformat(), emprestimo_id),
        )
        db.execute(
            "UPDATE livros SET copias_disponiveis = copias_disponiveis + 1 WHERE id = ?",
            (emprestimo["livro_id"],),
        )
        db.commit()
        flash("Devolução registrada com sucesso.", "ok")
    return redirect(url_for("emprestimos"))


@app.route("/relatorios")
def relatorios():
    db = get_db()
    disponiveis = db.execute(
        "SELECT * FROM livros WHERE copias_disponiveis > 0 ORDER BY titulo"
    ).fetchall()
    emprestados = db.execute(
        """
        SELECT e.id, l.titulo, u.nome, e.data_emprestimo
        FROM emprestimos e
        JOIN livros l ON l.id = e.livro_id
        JOIN usuarios u ON u.id = e.usuario_id
        WHERE e.data_devolucao IS NULL
        ORDER BY e.data_emprestimo DESC
        """
    ).fetchall()
    usuarios = db.execute("SELECT * FROM usuarios ORDER BY nome").fetchall()
    return render_template(
        "relatorios.html",
        disponiveis=disponiveis,
        emprestados=emprestados,
        usuarios=usuarios,
    )


if __name__ == "__main__":
    with app.app_context():
        init_db()
    app.run(debug=True)
