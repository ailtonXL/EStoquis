# EStoquis

SaaS de Controle de Estoque construído com Django 5, Python 3.12 e Pytest.  
Arquitetura modular, multi-tenant, com abordagem **Test-First**.

---

## Sumário

- [Visão Geral](#visão-geral)
- [Tecnologias](#tecnologias)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Modelagem](#modelagem)
- [Regras de Negócio](#regras-de-negócio)
- [Endpoints](#endpoints)
- [Como Rodar](#como-rodar)
- [Testes](#testes)
- [Especificações Gherkin](#especificações-gherkin)

---

## Visão Geral

O EStoquis é um backend SaaS que permite a empresas (**Tenants**) controlar seu estoque de produtos de forma isolada, segura e auditável. Cada empresa possui seus próprios produtos, categorias, fornecedores e histórico de movimentações.

---

## Tecnologias

| Tecnologia | Versão | Uso |
|---|---|---|
| Python | 3.12 | Linguagem principal |
| Django | 5.2 | Framework web |
| SQLite | — | Banco de dados (dev) |
| Pytest | 9.x | Runner de testes |
| pytest-django | 4.x | Integração Django + Pytest |

---

## Estrutura do Projeto

```
EStoquis/
├── manage.py
├── requirements.txt
├── pytest.ini
├── config/                        # Configuração central Django
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── apps/
│   ├── tenants/                   # Gerenciamento de empresas (Tenants)
│   │   └── models.py              # Tenant (name, slug, is_active)
│   ├── users/                     # Autenticação e usuários
│   │   ├── models.py              # User custom (AbstractUser + tenant + requires_password_change)
│   │   ├── services.py            # authenticate_with_saas_guard, change_password
│   │   ├── views.py               # POST /auth/change-password/
│   │   ├── urls.py
│   │   ├── middleware.py          # RequirePasswordChangeMiddleware
│   │   └── decorators.py         # @api_login_required (JSON 401)
│   └── inventory/                 # Módulo de estoque
│       ├── models.py              # Category, Supplier, StockItem, StockMovement
│       ├── services.py            # CRUD completo + movimentações + dashboard
│       ├── views.py               # API JSON + páginas HTML
│       ├── urls.py
│       └── admin.py
├── templates/
│   ├── base.html                  # Layout principal
│   ├── index.html                 # Landing page da API
│   └── inventory/
│       ├── dashboard.html         # Visão geral + últimas movimentações
│       ├── items.html             # Lista de produtos com criação inline
│       ├── item_detail.html       # Detalhe + registro de movimentação
│       ├── _sidebar.html          # Sidebar parcial
│       └── 404.html
├── static/
│   ├── css/main.css               # Design system (dark mode)
│   ├── css/inventory.css          # Estilos do módulo de estoque
│   ├── js/main.js                 # Smooth scroll + copy-on-click
│   └── js/inventory.js            # Criação de produto e movimentação via fetch
├── tests/
│   ├── authentication/
│   │   ├── test_tenant_login_rules.py     # Cenário A — tenant ativo/inativo
│   │   ├── test_password_change_rules.py  # Cenário B — primeiro acesso
│   │   └── test_change_password_api.py    # API de troca de senha (7 casos)
│   └── inventory/
│       └── test_stock_rules.py    # Cenário C — entrada, negativo, concorrência
└── docs/specs/
    └── auth_saas_inventory.feature  # Especificações em Gherkin
```

---

## Modelagem

### Tenant
| Campo | Tipo | Descrição |
|---|---|---|
| `name` | CharField | Nome da empresa |
| `slug` | SlugField | Identificador único |
| `is_active` | BooleanField | Desativar bloqueia **todos** os usuários vinculados |

### User (custom)
| Campo | Tipo | Descrição |
|---|---|---|
| `tenant` | FK → Tenant | Empresa do usuário |
| `requires_password_change` | BooleanField | `True` bloqueia acesso ao estoque até a troca |

### Category / Supplier
Ambos vinculados ao `Tenant`. Usados para classificar produtos e rastrear fornecedores.

### StockItem
| Campo | Descrição |
|---|---|
| `sku` | Código único por tenant |
| `name`, `description` | Identificação do produto |
| `quantity` | Saldo atual |
| `min_quantity` | Dispara alerta `is_low_stock` quando `quantity <= min_quantity` |
| `unit_price` | Preço unitário (opcional) |
| `category`, `supplier` | Referências opcionais |

### StockMovement
Registro imutável de cada `ENTRY` ou `EXIT` com `note` e `created_at`.

---

## Regras de Negócio

### A — Controle de Tenant Ativo/Inativo
- Login rejeitado com `code: tenant_inactive` se `tenant.is_active = False`, mesmo com credenciais corretas.
- Todas as rotas da API retornam `403` para usuários de tenants inativos.

### B — Troca de Senha Obrigatória no Primeiro Acesso
- Usuários criados têm `requires_password_change = True` por padrão.
- O `RequirePasswordChangeMiddleware` retorna `428` para qualquer rota `/inventory/*` enquanto a flag estiver ativa.
- Após `POST /auth/change-password/` com sucesso, a flag é zerada e o acesso é liberado.

### C — Integridade do Estoque
- Saídas que resultariam em saldo negativo lançam `NegativeStockError` e são rejeitadas.
- Todas as movimentações usam `select_for_update()` dentro de `transaction.atomic()` para evitar condições de corrida.

---

## Endpoints

### Páginas HTML (requer login)
| Rota | Descrição |
|---|---|
| `GET /` | Landing page da API |
| `GET /inventory/` | Dashboard com estatísticas e movimentações recentes |
| `GET /inventory/items/` | Lista de produtos com criação inline |
| `GET /inventory/items/<id>/` | Detalhe do produto + registro de movimentação |

### Auth
| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/auth/change-password/` | Altera senha e zera `requires_password_change` |

### API JSON — Inventário (requer login)
| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/inventory/health/` | Health check público |
| `GET` | `/inventory/api/dashboard/` | Estatísticas do tenant |
| `GET/POST` | `/inventory/api/categories/` | Listar / criar categorias |
| `GET/POST` | `/inventory/api/suppliers/` | Listar / criar fornecedores |
| `GET/POST` | `/inventory/api/items/` | Listar / criar produtos |
| `GET/PUT/DELETE` | `/inventory/api/items/<id>/` | Detalhe / editar / desativar |
| `GET/POST` | `/inventory/api/items/<id>/movements/` | Histórico / registrar ENTRY ou EXIT |

**Corpo para criar produto:**
```json
{
  "sku": "PROD-001",
  "name": "Parafuso M6",
  "quantity": 100,
  "min_quantity": 10,
  "unit_price": "0.25",
  "category_id": 1,
  "supplier_id": 1,
  "description": "Parafuso sextavado M6x20"
}
```

**Corpo para registrar movimentação:**
```json
{
  "movement_type": "EXIT",
  "quantity": 5,
  "note": "Pedido #42"
}
```

---

## Como Rodar

### 1. Ativar o ambiente virtual
```bash
source /home/xl/Codes/.venv/bin/activate
# ou, se criar um venv local:
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Aplicar migrations e criar superusuário
```bash
cd EStoquis
python manage.py migrate
python manage.py createsuperuser
```

### 3. Iniciar o servidor
```bash
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`.  
Para acessar o estoque, crie um **Tenant** e vincule o usuário a ele no painel `/admin/`.

---

## Testes

```bash
pytest -v
```

| Arquivo de teste | Cenários cobertos |
|---|---|
| `test_tenant_login_rules.py` | Bloqueio por tenant inativo; login com tenant ativo |
| `test_password_change_rules.py` | Restrição de acesso no primeiro login; liberação após troca |
| `test_change_password_api.py` | Sucesso, senha errada, senha fraca, campos ausentes, não autenticado |
| `test_stock_rules.py` | Entrada, bloqueio de negativo, uso de `select_for_update` |

**Resultado atual:** 14 testes, 0 falhas.

---

## Especificações Gherkin

As especificações completas dos cenários em linguagem natural estão em:

```
docs/specs/auth_saas_inventory.feature
```

