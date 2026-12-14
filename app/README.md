# Central IoT — App Flutter

## Setup

```bash
flutter pub get
```

Antes de rodar, ajuste o IP do hub em:
- `lib/services/hub_api_service.dart` (`baseUrl`)
- `lib/services/websocket_service.dart` (`wsUrl`)

(o ideal, num próximo passo, é mover isso para uma tela de configurações
dentro do app em vez de hardcoded)

## Rodando

```bash
flutter run
```

## Pendências conhecidas (próximos passos)

- [ ] Tela de configurações para IP do hub (evitar hardcode)
- [ ] Tratamento de reconexão/erro mais visível na UI
- [ ] Suporte a cor (RGB) além de brilho, para as luzes que suportam
- [ ] Ícones diferentes por tipo/fabricante de dispositivo
