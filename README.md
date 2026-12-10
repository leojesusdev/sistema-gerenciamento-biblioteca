# Biblioteca — versão web (Flask + SQLite)

Versão web do Sistema de Gerenciamento de Biblioteca do Projeto Integrado.
Mesmas regras do programa de console: cadastro de livros e usuários
(CPF validado), empréstimo, devolução, consulta, relatórios e exclusão
bloqueada com empréstimo ativo.

## Estrutura

```
web-biblioteca/
├── app.py              # Aplicação Flask + SQLite
├── api/index.py        # Entrada da Vercel
├── vercel.json         # Configuração da Vercel
├── requirements.txt    # Flask
├── templates/          # Páginas HTML (base, index, livros, usuarios, emprestimos, relatorios)
├── static/style.css    # Estilo da página
└── README.md
```

## Rodar localmente

```bash
cd web-biblioteca
pip install -r requirements.txt
python app.py
```

Abra http://127.0.0.1:5000

O banco `biblioteca.db` é criado automaticamente na primeira execução.

## Subir no GitHub

```bash
cd web-biblioteca
git init
git add .
git commit -m "Sistema de biblioteca web - Flask + SQLite"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/biblioteca-web.git
git push -u origin main
```

## Subir na Vercel

1. Acesse https://vercel.com e faça login com o GitHub.
2. Clique em **Add New > Project**.
3. Escolha o repositório `biblioteca-web` e clique em **Import**.
4. Não mude nada nas configurações (o `vercel.json` já aponta para `api/index.py`).
5. Clique em **Deploy** e aguarde. A Vercel dará um endereço, por exemplo
   `https://biblioteca-web.vercel.app`.

## Atenção: SQLite na Vercel

Na Vercel o sistema de arquivos é somente leitura, exceto `/tmp`.
Por isso o banco fica em `/tmp/biblioteca.db` quando a aplicação
roda na Vercel. Isso significa que **os dados cadastrados podem
ser apagados quando a Vercel reiniciar a função** — é o comportamento
esperado de uma demonstração com SQLite em serverless.

Para dados permanentes, o próximo passo seria trocar o SQLite por
um banco na nuvem (por exemplo, Vercel Postgres, Neon ou Turso),
mantendo as mesmas tabelas e rotas.
