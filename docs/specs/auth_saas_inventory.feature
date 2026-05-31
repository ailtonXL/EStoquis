Feature: Regras de autenticacao e estoque no SaaS EStoquis
  Como plataforma SaaS de controle de estoque
  Quero aplicar regras de multi-tenant, primeiro acesso e consistencia de estoque
  Para garantir seguranca e integridade dos dados

  Rule: Controle de cliente ativo/desativado
    Scenario: Login rejeitado quando empresa do usuario esta desativada
      Given um tenant com is_active igual a false
      And um usuario ativo vinculado a este tenant
      And a senha informada esta correta
      When o servico de autenticacao e executado
      Then o login deve ser rejeitado
      And o codigo de retorno deve ser "tenant_inactive"

    Scenario: Login permitido quando empresa e usuario estao ativos
      Given um tenant com is_active igual a true
      And um usuario com is_active igual a true vinculado a este tenant
      And a senha informada esta correta
      When o servico de autenticacao e executado
      Then o login deve ser permitido
      And o codigo de retorno deve ser "authenticated"

  Rule: Troca de senha obrigatoria no primeiro acesso
    Scenario: Usuario com senha provisoria e autenticado, mas com acesso restrito
      Given um usuario ativo com requires_password_change igual a true
      And o tenant deste usuario esta ativo
      When o usuario autentica com credenciais validas
      Then a autenticacao deve retornar sucesso parcial
      And o codigo de retorno deve ser "password_change_required"
      And o usuario nao deve acessar rotas de estoque ate trocar a senha

    Scenario: Usuario altera senha e libera acesso completo
      Given um usuario autenticado com requires_password_change igual a true
      When ele altera a senha com sucesso
      Then requires_password_change deve mudar para false
      And nos proximos logins o codigo de retorno deve ser "authenticated"
      And o usuario deve acessar normalmente os recursos de estoque

  Rule: Regras de estoque e concorrencia
    Scenario: Entrada de estoque aumenta saldo corretamente
      Given um item com quantidade inicial 10
      When uma entrada de estoque de 5 unidades e registrada
      Then a quantidade final deve ser 15
      And um movimento do tipo "ENTRY" deve ser registrado

    Scenario: Bloqueio de estoque negativo em saida
      Given um item com quantidade inicial 3
      When uma saida de 5 unidades e solicitada
      Then a operacao deve falhar com erro de estoque negativo
      And a quantidade do item deve permanecer 3

    Scenario: Concorrencia de atualizacao com select_for_update
      Given duas transacoes simultaneas sobre o mesmo item
      When ambas tentam atualizar a quantidade simultaneamente
      Then o sistema deve serializar o acesso com select_for_update
      And o saldo final nao deve apresentar condicao de corrida
