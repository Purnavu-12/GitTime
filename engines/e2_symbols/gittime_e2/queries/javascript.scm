(function_declaration name: (identifier) @symbol.name) @symbol.node
(generator_function_declaration name: (identifier) @symbol.name) @symbol.node
(class_declaration name: (identifier) @symbol.name) @symbol.node
(method_definition name: (_) @symbol.name) @symbol.node
(variable_declarator
  name: (identifier) @symbol.name
  value: [(arrow_function) (function_expression)] @symbol.value) @symbol.node
