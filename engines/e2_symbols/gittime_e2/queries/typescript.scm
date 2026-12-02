(function_declaration name: (identifier) @symbol.name) @symbol.node
(generator_function_declaration name: (identifier) @symbol.name) @symbol.node
(class_declaration name: (type_identifier) @symbol.name) @symbol.node
(method_definition name: (_) @symbol.name) @symbol.node
(variable_declarator
  name: (identifier) @symbol.name
  value: [(arrow_function) (function_expression)] @symbol.value) @symbol.node
(interface_declaration name: (type_identifier) @symbol.name) @symbol.node
(type_alias_declaration name: (type_identifier) @symbol.name) @symbol.node
(enum_declaration name: (identifier) @symbol.name) @symbol.node
