from __future__ import annotations

import os
from typing import TYPE_CHECKING, ClassVar, TypedDict

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Vertical
from textual.message import Message
from textual.theme import BUILTIN_THEMES
from textual.widgets import Static

from softnix_code_agent.cli.textual_ui.terminal_theme import TERMINAL_THEME_NAME
from softnix_code_agent.cli.textual_ui.widgets.no_markup_static import NoMarkupStatic
from softnix_code_agent.cli.textual_ui.widgets.provider_wizard import ProviderWizard
from softnix_code_agent.core.config import Backend, ModelConfig, ProviderConfig

if TYPE_CHECKING:
    from softnix_code_agent.core.config import VibeConfig

_ALL_THEMES = [TERMINAL_THEME_NAME] + sorted(
    k for k in BUILTIN_THEMES if k != "textual-ansi"
)

OPENAI_COMPATIBLE_PROVIDERS = [
    ("openai", "OpenAI (api.openai.com)"),
    ("softnix", "Softnix (genai.softnix.ai)"),
]


class SettingDefinition(TypedDict):
    key: str
    label: str
    type: str
    options: list[str]


ConfigChanges = dict[str, str | list[dict] | dict]


class ConfigApp(Container):
    can_focus = True
    can_focus_children = False

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("up", "move_up", "Up", show=False),
        Binding("down", "move_down", "Down", show=False),
        Binding("space", "toggle_setting", "Toggle", show=False),
        Binding("enter", "cycle", "Next", show=False),
        Binding("a", "add_provider", "Add Provider", show=False),
    ]

    class SettingChanged(Message):
        def __init__(self, key: str, value: str) -> None:
            super().__init__()
            self.key = key
            self.value = value

    class ConfigClosed(Message):
        def __init__(self, changes: dict[str, str | list | dict]) -> None:
            super().__init__()
            self.changes = changes

    def __init__(self, config: VibeConfig, *, has_terminal_theme: bool = False) -> None:
        super().__init__(id="config-app")
        self.config = config
        self.selected_index = 0
        self.changes: dict[str, str | list | dict] = {}

        themes = (
            _ALL_THEMES
            if has_terminal_theme
            else [t for t in _ALL_THEMES if t != TERMINAL_THEME_NAME]
        )

        self.settings: list[SettingDefinition] = [
            {
                "key": "active_model",
                "label": "Model",
                "type": "cycle",
                "options": [m.alias for m in self.config.models],
            },
            {
                "key": "textual_theme",
                "label": "Theme",
                "type": "cycle",
                "options": themes,
            },
        ]

        self.title_widget: Static | None = None
        self.setting_widgets: list[Static] = []
        self.help_widget: Static | None = None

    def _get_provider_display(self, model_alias: str) -> str:
        for model in self.config.models:
            if model.alias == model_alias:
                for provider in self.config.providers:
                    if provider.name == model.provider:
                        return f"[dim] ({provider.name} @ {provider.api_base})[/]"
        return ""

    def compose(self) -> ComposeResult:
        with Vertical(id="config-content"):
            self.title_widget = NoMarkupStatic("Settings", classes="settings-title")
            yield self.title_widget

            yield NoMarkupStatic("")

            for _ in self.settings:
                widget = NoMarkupStatic("", classes="settings-option")
                self.setting_widgets.append(widget)
                yield widget

            yield NoMarkupStatic("")

            provider_info = NoMarkupStatic(
                "OpenAI API Compatible Providers:", classes="settings-help"
            )
            yield provider_info

            for name, desc in OPENAI_COMPATIBLE_PROVIDERS:
                provider_line = NoMarkupStatic(f"  {name}: {desc}", classes="settings-option")
                yield provider_line

            yield NoMarkupStatic("")

            self.help_widget = NoMarkupStatic(
                "↑↓ navigate  Space/Enter toggle  A add provider  ESC exit",
                classes="settings-help",
            )
            yield self.help_widget

    def on_mount(self) -> None:
        self._update_display()
        self.focus()

    def _update_display(self) -> None:
        for i, (setting, widget) in enumerate(
            zip(self.settings, self.setting_widgets, strict=True)
        ):
            is_selected = i == self.selected_index
            cursor = "› " if is_selected else "  "

            label: str = setting["label"]
            raw_value = self.changes.get(
                setting["key"], getattr(self.config, setting["key"], "")
            )
            value: str = str(raw_value) if not isinstance(raw_value, (list, dict)) else ""
            provider_display = self._get_provider_display(value) if setting["key"] == "active_model" else ""

            text = f"{cursor}{label}: {value}{provider_display}"

            widget.update(text)

            widget.remove_class("settings-cursor-selected")
            widget.remove_class("settings-value-cycle-selected")
            widget.remove_class("settings-value-cycle-unselected")

            if is_selected:
                widget.add_class("settings-value-cycle-selected")
            else:
                widget.add_class("settings-value-cycle-unselected")

    def action_move_up(self) -> None:
        self.selected_index = (self.selected_index - 1) % len(self.settings)
        self._update_display()

    def action_move_down(self) -> None:
        self.selected_index = (self.selected_index + 1) % len(self.settings)
        self._update_display()

    def action_toggle_setting(self) -> None:
        setting = self.settings[self.selected_index]
        key: str = setting["key"]
        raw_current = self.changes.get(key, getattr(self.config, key))
        current: str = str(raw_current) if not isinstance(raw_current, (list, dict)) else ""

        options: list[str] = setting["options"]
        new_value = ""
        try:
            current_idx = options.index(current)
            next_idx = (current_idx + 1) % len(options)
            new_value = options[next_idx]
        except (ValueError, IndexError):
            new_value = options[0] if options else current

        self.changes[key] = new_value

        self.post_message(self.SettingChanged(key=key, value=new_value))

        self._update_display()

    def action_cycle(self) -> None:
        self.action_toggle_setting()

    def action_close(self) -> None:
        self.post_message(self.ConfigClosed(changes=dict(self.changes)))

    def on_blur(self, event: events.Blur) -> None:
        self.call_after_refresh(self.focus)

    def action_add_provider(self) -> None:
        self.run_worker(self._show_wizard(), exclusive=True)

    async def _show_wizard(self) -> None:
        wizard = ProviderWizard(self.config)
        await self.mount(wizard)
        wizard.focus()

    async def on_provider_wizard_wizard_completed(
        self, message: ProviderWizard.WizardCompleted
    ) -> None:
        await self._remove_provider_wizard(message)

        backend = (
            Backend.GENERIC if message.provider_name == "softnix" else Backend.OPENAI
        )
        api_style = (
            "openai-functions" if message.provider_name == "softnix" else "openai"
        )
        new_provider = ProviderConfig(
            name=message.provider_name,
            api_base=message.api_base,
            api_key_env_var=message.api_key_env_var,
            api_style=api_style,
            backend=backend,
        )

        new_model = ModelConfig(
            name=message.model,
            provider=message.provider_name,
            alias=f"{message.provider_name}-{message.model}",
            input_price=0.0,
            output_price=0.0,
        )

        existing_provider_names = {p.name for p in self.config.providers}
        if message.provider_name not in existing_provider_names:
            providers_update = self.config.providers + [new_provider]
        else:
            providers_update = [
                p if p.name != message.provider_name else new_provider
                for p in self.config.providers
            ]

        models_update = [
            model for model in self.config.models if model.alias != new_model.alias
        ] + [new_model]

        os.environ[message.api_key_env_var] = message.api_key

        self.changes["providers"] = providers_update
        self.changes["models"] = models_update
        self.changes["active_model"] = new_model.alias

        self.post_message(
            self.ConfigClosed(
                changes={
                    "providers": [p.model_dump() for p in providers_update],
                    "models": [m.model_dump() for m in models_update],
                    "active_model": new_model.alias,
                }
            )
        )

    async def on_provider_wizard_wizard_cancelled(
        self, message: ProviderWizard.WizardCancelled
    ) -> None:
        await self._remove_provider_wizard(message)
        self.focus()

    async def _remove_provider_wizard(
        self,
        message: ProviderWizard.WizardCompleted | ProviderWizard.WizardCancelled,
    ) -> None:
        sender = getattr(message, "sender", None)
        if sender is not None:
            await sender.remove()
            return

        try:
            wizard = self.query_one(ProviderWizard)
        except Exception:
            return

        await wizard.remove()
