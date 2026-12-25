<template>
  <div class="kanban-side">
    <!-- Home -->
    <template v-if="store.subMode === 'home'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('agile.modules.kanban.side.home.eyebrow') }}</p>
        <h2>{{ store.board?.name || $t('agile.modules.kanban.side.home.title') }}</h2>
        <p>{{ $t('agile.modules.kanban.side.home.subtitle') }}</p>
      </header>

      <div v-if="!store.initialized" class="side-state">
        <i class="fa-solid fa-wand-magic-sparkles" aria-hidden="true"></i>
        <p>{{ $t('agile.modules.kanban.side.home.not_initialized') }}</p>
      </div>

      <template v-else>
        <div class="scope-box">
          <span class="scope-box__label">{{ $t('agile.modules.kanban.side.home.scope_label') }}</span>
          <strong>{{ scopeDisplay }}</strong>
          <small>{{ $t('agile.modules.kanban.side.home.ai_configured', { count: store.aiAgents.length }) }}</small>
        </div>

        <div class="mini-stats">
          <div class="mini-stat mini-stat--agent">
            <strong>{{ store.summary?.by_waiting.agent ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.needs_agent') }}</span>
          </div>
          <div class="mini-stat">
            <strong>{{ store.summary?.by_waiting.human ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.needs_human') }}</span>
          </div>
          <div class="mini-stat">
            <strong>{{ store.summary?.ai_ideas ?? 0 }}</strong>
            <span>{{ $t('agile.modules.kanban.main.stats.ai_ideas') }}</span>
          </div>
        </div>

        <div class="home-actions">
          <button type="button" class="side-button side-button--primary" @click="store.startNew()">
            <i class="fa-solid fa-plus" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.home.new') }}
          </button>
          <button type="button" class="side-button" @click="store.startSettings()">
            <i class="fa-solid fa-sliders" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.home.settings') }}
          </button>
          <button type="button" class="side-button" @click="store.startTransfer()">
            <i class="fa-solid fa-right-left" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.home.transfer') }}
          </button>
        </div>

        <section class="queue-section">
          <div class="queue-section__head">
            <h3>{{ $t('agile.modules.kanban.side.home.queues.agent.title') }}</h3>
            <span>{{ store.agentQueue.length }}</span>
          </div>
          <p class="queue-section__hint">{{ $t('agile.modules.kanban.side.home.queues.agent.hint') }}</p>
          <div v-if="store.agentQueue.length" class="queue-list">
            <button
              v-for="item in store.agentQueue"
              :key="item.item_id"
              type="button"
              class="queue-item"
              @click="store.selectItem(item.item_id)"
            >
              <span class="queue-item__priority" :class="`priority--${item.priority}`"></span>
              <span class="queue-item__body">
                <strong>{{ item.title }}</strong>
                <small>
                  {{ $t(`agile.modules.kanban.main.kinds.${item.kind}`) }}
                  ·
                  {{ authorName(item.author) }}
                </small>
              </span>
              <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
            </button>
          </div>
          <p v-else class="queue-empty">{{ $t('agile.modules.kanban.side.home.queues.empty') }}</p>
        </section>

        <section class="queue-section">
          <div class="queue-section__head">
            <h3>{{ $t('agile.modules.kanban.side.home.queues.human.title') }}</h3>
            <span>{{ store.humanQueue.length }}</span>
          </div>
          <p class="queue-section__hint">{{ $t('agile.modules.kanban.side.home.queues.human.hint') }}</p>
          <div v-if="store.humanQueue.length" class="queue-list">
            <button
              v-for="item in store.humanQueue"
              :key="item.item_id"
              type="button"
              class="queue-item"
              @click="store.selectItem(item.item_id)"
            >
              <span class="queue-item__priority" :class="`priority--${item.priority}`"></span>
              <span class="queue-item__body">
                <strong>{{ item.title }}</strong>
                <small>
                  {{ $t(`agile.modules.kanban.main.kinds.${item.kind}`) }}
                  ·
                  {{ authorName(item.author) }}
                </small>
              </span>
              <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
            </button>
          </div>
          <p v-else class="queue-empty">{{ $t('agile.modules.kanban.side.home.queues.empty') }}</p>
        </section>

        <section class="queue-section">
          <div class="queue-section__head">
            <h3>{{ $t('agile.modules.kanban.side.home.queues.ideas.title') }}</h3>
            <span>{{ store.aiIdeas.length }}</span>
          </div>
          <p class="queue-section__hint">{{ $t('agile.modules.kanban.side.home.queues.ideas.hint') }}</p>
          <div v-if="store.aiIdeas.length" class="queue-list">
            <button
              v-for="item in store.aiIdeas"
              :key="item.item_id"
              type="button"
              class="queue-item"
              @click="store.selectItem(item.item_id)"
            >
              <span class="queue-item__priority" :class="`priority--${item.priority}`"></span>
              <span class="queue-item__body">
                <strong>{{ item.title }}</strong>
                <small>{{ authorName(item.author) }} · {{ formatTime(item.created_at) }}</small>
              </span>
              <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
            </button>
          </div>
          <p v-else class="queue-empty">{{ $t('agile.modules.kanban.side.home.queues.ideas.empty') }}</p>
        </section>

        <p class="global-note">
          <i class="fa-solid fa-database" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.side.home.note') }}
        </p>
      </template>
    </template>

    <!-- Settings -->
    <template v-else-if="store.subMode === 'settings'">
      <header class="side-head">
        <button type="button" class="back-button" @click="store.startHome()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.side.settings.back') }}
        </button>
        <p class="side-head__eyebrow">{{ $t('agile.modules.kanban.side.settings.eyebrow') }}</p>
        <h2>{{ $t('agile.modules.kanban.side.settings.title') }}</h2>
        <p>{{ $t('agile.modules.kanban.side.settings.subtitle') }}</p>
      </header>

      <section class="settings-section">
        <h3>{{ $t('agile.modules.kanban.side.settings.board.title') }}</h3>
        <label class="side-field">
          <span>{{ $t('agile.modules.kanban.side.settings.board.name') }}</span>
          <input v-model="store.settingsName" type="text" maxlength="120" />
        </label>
        <label class="side-field">
          <span>{{ $t('agile.modules.kanban.side.settings.board.description') }}</span>
          <textarea v-model="store.settingsDescription" rows="3" maxlength="4000"></textarea>
        </label>
        <div v-if="store.settingsError" class="side-alert side-alert--error">{{ store.settingsError }}</div>
        <div class="inline-actions">
          <button
            type="button"
            class="side-button side-button--primary"
            :disabled="store.settingsSaving"
            @click="saveSettings"
          >
            {{ store.settingsSaving
              ? $t('agile.modules.kanban.side.settings.board.saving')
              : $t('agile.modules.kanban.side.settings.board.save') }}
          </button>
          <span v-if="store.settingsSavedAt" class="saved-note">
            <i class="fa-solid fa-check" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.settings.board.saved') }}
          </span>
        </div>
      </section>

      <section class="settings-section">
        <h3>{{ $t('agile.modules.kanban.side.settings.scope.title') }}</h3>
        <div class="scope-lock">
          <strong>{{ scopeDisplay }}</strong>
          <small>{{ $t('agile.modules.kanban.side.settings.scope.locked') }}</small>
        </div>
      </section>

      <section class="settings-section">
        <div class="section-head">
          <div>
            <h3>{{ $t('agile.modules.kanban.side.settings.providers.title') }}</h3>
            <p class="hint">{{ $t('agile.modules.kanban.side.settings.providers.hint') }}</p>
          </div>
        </div>
        <div class="provider-list">
          <div v-for="provider in store.aiProviders" :key="provider.provider_id" class="provider-row">
            <div class="provider-row__body">
              <strong>{{ provider.display_name || provider.name }} <small>({{ provider.name }})</small></strong>
              <span class="provider-row__versions">
                {{ provider.versions.length ? provider.versions.join(', ') : $t('agile.modules.kanban.side.settings.providers.no_versions') }}
              </span>
            </div>
            <div class="provider-row__actions">
              <button type="button" class="mini-button" @click="store.editProvider(provider)">
                {{ $t('agile.modules.kanban.side.settings.common.edit') }}
              </button>
              <button type="button" class="mini-button mini-button--danger" @click="removeProvider(provider)">
                {{ $t('agile.modules.kanban.side.settings.common.delete') }}
              </button>
            </div>
          </div>
        </div>
        <div class="provider-form">
          <h4>
            {{ store.providerEditingId === null
              ? $t('agile.modules.kanban.side.settings.providers.add_title')
              : $t('agile.modules.kanban.side.settings.providers.edit_title') }}
          </h4>
          <div class="side-grid">
            <label class="side-field">
              <span>{{ $t('agile.modules.kanban.side.settings.providers.name') }}</span>
              <input
                v-model="store.providerName"
                type="text"
                maxlength="80"
                :disabled="store.providerEditingId !== null"
                placeholder="deepseek"
              />
            </label>
            <label class="side-field">
              <span>{{ $t('agile.modules.kanban.side.settings.providers.display_name') }}</span>
              <input v-model="store.providerDisplayName" type="text" maxlength="120" placeholder="DeepSeek" />
            </label>
          </div>
          <label class="side-field">
            <span>{{ $t('agile.modules.kanban.side.settings.providers.versions') }}</span>
            <input
              v-model="store.providerVersions"
              type="text"
              :placeholder="$t('agile.modules.kanban.side.settings.providers.versions_placeholder')"
            />
          </label>
          <div v-if="store.providerError" class="side-alert side-alert--error">{{ store.providerError }}</div>
          <div class="inline-actions">
            <button
              type="button"
              class="side-button side-button--primary"
              :disabled="store.providerSaving"
              @click="store.saveProvider()"
            >
              {{ store.providerEditingId === null
                ? $t('agile.modules.kanban.side.settings.providers.add')
                : $t('agile.modules.kanban.side.settings.providers.save') }}
            </button>
            <button
              v-if="store.providerEditingId !== null"
              type="button"
              class="side-button"
              @click="store.resetProviderForm()"
            >
              {{ $t('agile.modules.kanban.side.settings.common.cancel') }}
            </button>
          </div>
        </div>
      </section>

      <section class="settings-section">
        <div class="section-head">
          <div>
            <h3>{{ $t('agile.modules.kanban.side.settings.agents.title') }}</h3>
            <p class="hint">{{ $t('agile.modules.kanban.side.settings.agents.hint') }}</p>
          </div>
          <button type="button" class="side-button" @click="store.startNewAgent()">
            <i class="fa-solid fa-plus" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.settings.agents.add') }}
          </button>
        </div>
        <p v-if="!store.aiAgents.length" class="queue-empty">{{ $t('agile.modules.kanban.side.settings.agents.empty') }}</p>
        <div v-else class="agent-cards">
          <article v-for="agent in store.aiAgents" :key="agent.agent_id" class="agent-card">
            <div class="agent-card__head">
              <div>
                <strong>{{ agent.name || agent.identity }}</strong>
                <span class="agent-card__identity">@{{ agent.identity }}</span>
              </div>
              <div class="agent-card__badges">
                <span class="badge" :class="agent.instance_type === 'harness' ? 'badge--harness' : 'badge--api'">
                  {{ $t(`agile.modules.kanban.instance_types.${agent.instance_type}`) }}
                </span>
                <span v-if="agent.is_default_responder" class="badge badge--default">
                  {{ $t('agile.modules.kanban.side.settings.agents.default_badge') }}
                </span>
                <span v-if="!agent.enabled" class="badge badge--disabled">
                  {{ $t('agile.modules.kanban.side.settings.agents.disabled_badge') }}
                </span>
              </div>
            </div>
            <p class="agent-card__meta">
              {{ agent.provider }} / {{ agent.version }} ·
              {{ $t(`agile.modules.kanban.trigger_modes.${agent.trigger_mode}`) }}
            </p>
            <p class="agent-card__prompt">{{ agent.prompt }}</p>
            <p v-if="agent.credential_ref" class="agent-card__ref">
              {{ $t('agile.modules.kanban.side.settings.agents.credential') }}: {{ agent.credential_ref }}
            </p>
            <div class="inline-actions">
              <button type="button" class="mini-button" @click="store.startEditAgent(agent)">
                {{ $t('agile.modules.kanban.side.settings.common.edit') }}
              </button>
              <button type="button" class="mini-button mini-button--danger" @click="removeAgent(agent)">
                {{ $t('agile.modules.kanban.side.settings.common.delete') }}
              </button>
            </div>
          </article>
        </div>

        <div v-if="store.agentDraft" class="agent-form">
          <h4>
            {{ store.agentEditingId === null
              ? $t('agile.modules.kanban.side.settings.agents.new_title')
              : $t('agile.modules.kanban.side.settings.agents.edit_title') }}
          </h4>
          <KanbanAgentEditor
            :model-value="store.agentDraft"
            :providers="store.aiProviders"
            :trigger-modes="store.options?.trigger_modes || []"
            :instance-types="store.options?.instance_types || []"
            @update:model-value="onAgentDraft"
          />
          <div v-if="store.agentError" class="side-alert side-alert--error">{{ store.agentError }}</div>
          <div class="inline-actions">
            <button
              type="button"
              class="side-button side-button--primary"
              :disabled="store.agentSaving"
              @click="store.saveAgent()"
            >
              {{ store.agentSaving
                ? $t('agile.modules.kanban.side.settings.agents.saving')
                : $t('agile.modules.kanban.side.settings.agents.save') }}
            </button>
            <button type="button" class="side-button" @click="store.resetAgentForm()">
              {{ $t('agile.modules.kanban.side.settings.common.cancel') }}
            </button>
          </div>
        </div>
      </section>

      <section class="settings-section">
        <div class="section-head">
          <div>
            <h3>{{ $t('agile.modules.kanban.side.settings.transfers.title') }}</h3>
            <p class="hint">{{ $t('agile.modules.kanban.side.settings.transfers.hint') }}</p>
          </div>
          <button type="button" class="mini-button" @click="store.loadTransferAudits()">
            {{ $t('agile.modules.kanban.side.settings.common.refresh') }}
          </button>
        </div>
        <p v-if="store.transfersLoading" class="muted">{{ $t('agile.modules.kanban.side.settings.transfers.loading') }}</p>
        <p v-else-if="!store.transfers.length" class="queue-empty">
          {{ $t('agile.modules.kanban.side.settings.transfers.empty') }}
        </p>
        <div v-else class="transfer-audit-list">
          <article v-for="audit in store.transfers" :key="audit.transfer_id" class="transfer-audit">
            <div class="transfer-audit__head">
              <strong>{{ audit.item_title }}</strong>
              <span class="badge" :class="audit.mode === 'move' ? 'badge--move' : 'badge--copy'">
                {{ audit.mode === 'move'
                  ? $t('agile.modules.kanban.side.transfer.move')
                  : $t('agile.modules.kanban.side.transfer.copy') }}
              </span>
            </div>
            <p class="transfer-audit__route">
              {{ audit.source_board_name || audit.source_board_kind }} #{{ audit.source_item_id }}
              <i class="fa-solid fa-arrow-right" aria-hidden="true"></i>
              {{ audit.target_board_name || audit.target_board_kind }} #{{ audit.target_item_id }}
            </p>
            <p class="transfer-audit__meta">
              {{ formatTime(audit.created_at) }} ·
              {{ $t('agile.modules.kanban.side.settings.transfers.waiting') }}:
              {{ $t(`agile.modules.kanban.main.waiting.${audit.waiting_on_before}`) }}
              →
              {{ $t(`agile.modules.kanban.main.waiting.${audit.waiting_on_after}`) }}
            </p>
          </article>
        </div>
      </section>
    </template>

    <!-- Transfer -->
    <template v-else-if="store.subMode === 'transfer'">
      <header class="side-head">
        <button type="button" class="back-button" @click="store.cancelTransfer()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.side.transfer.back') }}
        </button>
        <p class="side-head__eyebrow">{{ $t('agile.modules.kanban.side.transfer.eyebrow') }}</p>
        <h2>{{ $t('agile.modules.kanban.side.transfer.title') }}</h2>
        <p>{{ $t('agile.modules.kanban.side.transfer.subtitle') }}</p>
      </header>

      <div v-if="store.transferResult" class="transfer-result">
        <h3>
          <i class="fa-solid fa-circle-check" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.side.transfer.result_title') }}
        </h3>
        <p>
          {{ $t('agile.modules.kanban.side.transfer.result_summary', {
            count: store.transferResult.count,
            mode: store.transferResult.mode === 'move'
              ? $t('agile.modules.kanban.side.transfer.move')
              : $t('agile.modules.kanban.side.transfer.copy'),
          }) }}
        </p>
        <p v-if="store.transferResult.downgraded_count" class="warning-note">
          {{ $t('agile.modules.kanban.side.transfer.downgraded', {
            count: store.transferResult.downgraded_count,
          }) }}
        </p>
        <ul class="transfer-result__list">
          <li v-for="entry in store.transferResult.items" :key="entry.target_item_id">
            <strong>{{ entry.title }}</strong>
            <small>
              #{{ entry.source_item_id }} → #{{ entry.target_item_id }}
              ·
              {{ $t(`agile.modules.kanban.main.waiting.${entry.waiting_on_after}`) }}
              <template v-if="entry.downgraded">({{ $t('agile.modules.kanban.side.transfer.downgraded_badge') }})</template>
            </small>
          </li>
        </ul>
        <div class="inline-actions">
          <button type="button" class="side-button side-button--primary" @click="store.startHome()">
            {{ $t('agile.modules.kanban.side.transfer.done') }}
          </button>
          <button type="button" class="side-button" @click="store.startTransfer()">
            {{ $t('agile.modules.kanban.side.transfer.again') }}
          </button>
        </div>
      </div>

      <template v-else>
        <div v-if="store.transferLoading" class="side-state">
          <span class="spinner" aria-hidden="true"></span>
          {{ $t('agile.modules.kanban.side.transfer.loading') }}
        </div>
        <template v-else>
          <section class="transfer-section">
            <h3>{{ $t('agile.modules.kanban.side.transfer.items_title') }}</h3>
            <p v-if="!store.items.length" class="queue-empty">{{ $t('agile.modules.kanban.side.transfer.no_items') }}</p>
            <div v-else class="transfer-items">
              <label v-for="item in store.items" :key="item.item_id" class="transfer-item">
                <input
                  type="checkbox"
                  :checked="store.transferSelectedIds.includes(item.item_id)"
                  @change="store.toggleTransferItem(item.item_id)"
                />
                <span class="transfer-item__body">
                  <strong>{{ item.title }}</strong>
                  <small>
                    #{{ item.item_id }} ·
                    {{ $t(`agile.modules.kanban.main.kinds.${item.kind}`) }} ·
                    {{ $t(`agile.modules.kanban.main.waiting.${item.waiting_on}`) }}
                    <template v-if="item.assigned_agent"> · {{ item.assigned_agent }}</template>
                  </small>
                </span>
              </label>
            </div>
          </section>

          <section class="transfer-section">
            <h3>{{ $t('agile.modules.kanban.side.transfer.target_title') }}</h3>
            <p v-if="!store.transferCandidates.length" class="queue-empty">
              {{ $t('agile.modules.kanban.side.transfer.no_targets') }}
            </p>
            <select
              v-else
              class="side-select"
              :value="store.transferTargetKey"
              @change="onTransferTargetChange"
            >
              <option
                v-for="choice in store.transferCandidates"
                :key="`${choice.kind}:${choice.board_id ?? 'harness'}`"
                :value="choice.kind === 'harness_board' ? 'harness_board' : `kanban:${choice.board_id}`"
              >
                <template v-if="choice.kind === 'harness_board'">
                  {{ $t('agile.modules.kanban.side.transfer.harness_board', { name: choice.name }) }}
                </template>
                <template v-else-if="choice.plan_name && choice.module_name">
                  {{ $t('agile.modules.kanban.side.transfer.kanban_board_with_location', {
                    name: choice.name,
                    plan: choice.plan_name,
                    module: choice.module_name,
                    count: choice.item_count,
                    scope: choice.scope_display || $t('agile.modules.kanban.scope_types.generic'),
                  }) }}
                </template>
                <template v-else>
                  {{ $t('agile.modules.kanban.side.transfer.kanban_board', {
                    name: choice.name,
                    count: choice.item_count,
                    scope: choice.scope_display || $t('agile.modules.kanban.scope_types.generic'),
                  }) }}
                </template>
              </option>
            </select>
          </section>

          <section class="transfer-section">
            <h3>{{ $t('agile.modules.kanban.side.transfer.mode_title') }}</h3>
            <label class="side-check">
              <input
                type="radio"
                name="kanban-transfer-mode"
                value="copy"
                :checked="store.transferMode === 'copy'"
                @change="store.setTransferMode('copy')"
              />
              <span>
                {{ $t('agile.modules.kanban.side.transfer.copy') }}
                <small>{{ $t('agile.modules.kanban.side.transfer.copy_hint') }}</small>
              </span>
            </label>
            <label class="side-check">
              <input
                type="radio"
                name="kanban-transfer-mode"
                value="move"
                :checked="store.transferMode === 'move'"
                @change="store.setTransferMode('move')"
              />
              <span>
                {{ $t('agile.modules.kanban.side.transfer.move') }}
                <small>{{ $t('agile.modules.kanban.side.transfer.move_hint') }}</small>
              </span>
            </label>
          </section>

          <div v-if="store.transferError" class="side-alert side-alert--error">{{ store.transferError }}</div>
          <div class="inline-actions">
            <button
              type="button"
              class="side-button side-button--primary"
              :disabled="store.transferBusy || !store.transferSelectedIds.length || !store.transferTargetKey"
              @click="store.submitTransfer()"
            >
              <i class="fa-solid" :class="store.transferBusy ? 'fa-spinner fa-spin' : 'fa-right-left'" aria-hidden="true"></i>
              {{ store.transferBusy
                ? $t('agile.modules.kanban.side.transfer.submitting')
                : $t('agile.modules.kanban.side.transfer.submit') }}
            </button>
            <button type="button" class="side-button" @click="store.cancelTransfer()">
              {{ $t('agile.modules.kanban.side.settings.common.cancel') }}
            </button>
          </div>
        </template>
      </template>
    </template>

    <!-- New / edit form -->
    <form v-else-if="store.subMode === 'new' || store.subMode === 'edit'" class="side-form" @submit.prevent="submitForm">
      <header class="side-head">
        <button type="button" class="back-button" @click="store.cancelForm()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ $t('agile.modules.kanban.side.form.back') }}
        </button>
        <p class="side-head__eyebrow">
          {{ store.subMode === 'new'
            ? $t('agile.modules.kanban.side.form.new_eyebrow')
            : $t('agile.modules.kanban.side.form.edit_eyebrow') }}
        </p>
        <h2>
          {{ store.subMode === 'new'
            ? $t('agile.modules.kanban.side.form.new_title')
            : $t('agile.modules.kanban.side.form.edit_title') }}
        </h2>
        <p>{{ $t('agile.modules.kanban.side.form.subtitle') }}</p>
      </header>

      <label class="side-field">
        <span>{{ $t('agile.modules.kanban.side.form.fields.title') }} <em>*</em></span>
        <input
          v-model="store.form.title"
          required
          maxlength="160"
          :placeholder="$t('agile.modules.kanban.side.form.title_placeholder')"
        />
      </label>

      <label class="side-field">
        <span>{{ $t('agile.modules.kanban.side.form.fields.body') }}</span>
        <textarea
          v-model="store.form.body"
          rows="7"
          maxlength="40000"
          :placeholder="$t('agile.modules.kanban.side.form.body_placeholder')"
        ></textarea>
      </label>

      <div class="side-grid">
        <label class="side-field">
          <span>{{ $t('agile.modules.kanban.side.form.fields.kind') }}</span>
          <select v-model="store.form.kind">
            <option v-for="kind in store.kinds" :key="kind.key" :value="kind.key">
              {{ $t(`agile.modules.kanban.main.kinds.${kind.key}`) }}
            </option>
          </select>
        </label>
        <label class="side-field">
          <span>{{ $t('agile.modules.kanban.side.form.fields.priority') }}</span>
          <select v-model="store.form.priority">
            <option v-for="priority in store.priorities" :key="priority.key" :value="priority.key">
              {{ $t(`agile.modules.kanban.main.priorities.${priority.key}`) }}
            </option>
          </select>
        </label>
      </div>

      <label class="side-field">
        <span>{{ $t('agile.modules.kanban.side.form.fields.tags') }}</span>
        <input
          v-model="store.form.tags"
          maxlength="300"
          :placeholder="$t('agile.modules.kanban.side.form.tags_placeholder')"
        />
      </label>

      <label class="side-field">
        <span>{{ $t('agile.modules.kanban.side.form.fields.assigned_agent') }}</span>
        <select v-model="store.form.assignedAgent">
          <option value="">{{ $t('agile.modules.kanban.side.form.none_agent') }}</option>
          <option v-for="agent in store.enabledAgents" :key="agent.agent_id" :value="agent.identity">
            {{ agent.name }} (@{{ agent.identity }})
          </option>
        </select>
      </label>

      <label v-if="store.subMode === 'new'" class="side-check">
        <input v-model="store.form.needsResponse" type="checkbox" />
        <span>
          {{ $t('agile.modules.kanban.side.form.needs_response') }}
          <small>
            {{ store.enabledAgents.length
              ? $t('agile.modules.kanban.side.form.needs_response_hint')
              : $t('agile.modules.kanban.side.form.needs_response_no_ai') }}
          </small>
        </span>
      </label>

      <div v-if="store.saveError" class="side-alert side-alert--error" role="alert">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        {{ store.saveError }}
      </div>

      <div class="form-actions">
        <button type="submit" class="side-button side-button--primary" :disabled="store.saving">
          <i class="fa-solid" :class="store.saving ? 'fa-spinner fa-spin' : 'fa-floppy-disk'" aria-hidden="true"></i>
          {{ store.saving
            ? $t('agile.modules.kanban.side.form.saving')
            : $t('agile.modules.kanban.side.form.save') }}
        </button>
        <button type="button" class="side-button" @click="store.cancelForm()">
          {{ $t('agile.modules.kanban.side.form.cancel') }}
        </button>
      </div>
    </form>

    <!-- Item detail -->
    <template v-else>
      <div class="side-head side-head--detail">
        <div class="side-head__row">
          <button type="button" class="back-button" @click="store.startHome()">
            <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
            {{ $t('agile.modules.kanban.side.detail.back') }}
          </button>
          <div class="detail-actions">
            <button
              v-if="store.selectedItem"
              type="button"
              class="side-button side-button--small"
              @click="store.startTransfer([store.selectedItem.item_id])"
            >
              <i class="fa-solid fa-right-left" aria-hidden="true"></i>
              {{ $t('agile.modules.kanban.side.detail.transfer') }}
            </button>
            <button
              v-if="store.selectedItem"
              type="button"
              class="side-button side-button--small"
              @click="store.startEdit()"
            >
              <i class="fa-solid fa-pen" aria-hidden="true"></i>
              {{ $t('agile.modules.kanban.side.detail.edit') }}
            </button>
          </div>
        </div>
      </div>

      <div v-if="store.detailLoading && !store.selectedItem" class="side-state">
        <span class="spinner" aria-hidden="true"></span>
        {{ $t('agile.modules.kanban.side.detail.loading') }}
      </div>
      <div v-else-if="store.detailError" class="side-state side-state--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <p>{{ store.detailError }}</p>
        <button type="button" class="side-button" @click="retryDetail">
          {{ $t('agile.modules.kanban.common.retry') }}
        </button>
      </div>
      <template v-else-if="store.selectedItem">
        <div class="detail-header">
          <div class="detail-badges">
            <span class="detail-badge kind-badge">{{ $t(`agile.modules.kanban.main.kinds.${store.selectedItem.kind}`) }}</span>
            <span class="detail-badge">{{ $t(`agile.modules.kanban.main.priorities.${store.selectedItem.priority}`) }}</span>
            <span class="detail-badge" :class="{ 'is-agent': store.selectedItem.author !== 'human' }">
              {{ authorName(store.selectedItem.author) }}
            </span>
          </div>
          <h2>{{ store.selectedItem.title }}</h2>
          <p class="detail-meta">
            #{{ store.selectedItem.item_id }}
            <span>·</span>
            {{ formatTime(store.selectedItem.created_at) }}
            <span>·</span>
            {{ $t('agile.modules.kanban.side.detail.updated', { time: formatTime(store.selectedItem.updated_at) }) }}
          </p>
        </div>

        <div class="detail-controls">
          <label class="side-field side-field--inline">
            <span>{{ $t('agile.modules.kanban.side.detail.move_label') }}</span>
            <select :value="store.selectedItem.status" @change="handleStatusChange">
              <option v-for="lane in sortedLanes" :key="lane.key" :value="lane.key">
                {{ $t(`agile.modules.kanban.main.lanes.${lane.key}`) }}
              </option>
            </select>
          </label>
          <label class="side-field side-field--inline">
            <span>{{ $t('agile.modules.kanban.side.detail.assigned_to') }}</span>
            <select :value="store.selectedItem.assigned_agent" @change="handleAssignChange">
              <option value="">{{ $t('agile.modules.kanban.side.detail.unassigned') }}</option>
              <option v-for="agent in store.enabledAgents" :key="agent.agent_id" :value="agent.identity">
                {{ agent.name }} (@{{ agent.identity }})
              </option>
              <option
                v-if="store.selectedItem.assigned_agent && !store.enabledAgents.some((a) => a.identity === store.selectedItem?.assigned_agent)"
                :value="store.selectedItem.assigned_agent"
              >
                {{ store.selectedItem.assigned_agent }}
              </option>
            </select>
          </label>
          <span
            v-if="store.selectedItem.waiting_on !== 'none'"
            class="detail-waiting"
            :class="`waiting--${store.selectedItem.waiting_on}`"
          >
            <i class="fa-solid fa-circle-dot" aria-hidden="true"></i>
            {{ $t(`agile.modules.kanban.main.waiting.${store.selectedItem.waiting_on}`) }}
          </span>
        </div>

        <div v-if="store.selectedItem.source_board_kind" class="source-box">
          <strong>{{ $t('agile.modules.kanban.side.detail.source_title') }}</strong>
          <span>
            {{ store.selectedItem.source_board_name || store.selectedItem.source_board_kind }}
            #{{ store.selectedItem.source_item_id }}
            · {{ formatTime(store.selectedItem.imported_at) }}
          </span>
        </div>

        <div v-if="store.selectedItem.tags" class="detail-tags">
          <span v-for="tag in tagsOf(store.selectedItem.tags)" :key="tag">{{ tag }}</span>
        </div>

        <section class="detail-body">
          <MarkdownView v-if="store.selectedItem.body" :markdown="store.selectedItem.body" />
          <p v-else class="muted">{{ $t('agile.modules.kanban.side.detail.no_body') }}</p>
        </section>

        <section class="comments">
          <div class="comments__head">
            <h3>{{ $t('agile.modules.kanban.side.detail.comments') }}</h3>
            <span>{{ store.selectedItem.comment_count }}</span>
          </div>

          <div v-if="store.selectedItem.comments.length" class="comment-list">
            <article
              v-for="comment in store.selectedItem.comments"
              :key="comment.comment_id"
              class="comment"
              :class="{ 'comment--agent': comment.author !== 'human' }"
            >
              <div class="comment__head">
                <span class="comment__author">
                  <i class="fa-solid" :class="comment.author === 'human' ? 'fa-user' : 'fa-microchip'" aria-hidden="true"></i>
                  {{ authorName(comment.author) }}
                </span>
                <time>{{ formatTime(comment.created_at) }}</time>
              </div>
              <p>{{ comment.body }}</p>
            </article>
          </div>
          <p v-else class="muted">{{ $t('agile.modules.kanban.side.detail.no_comments') }}</p>

          <form class="reply-form" @submit.prevent="submitReply">
            <label class="side-field">
              <span>{{ $t('agile.modules.kanban.side.detail.reply_label') }}</span>
              <textarea
                v-model="replyText"
                rows="4"
                maxlength="20000"
                :placeholder="$t('agile.modules.kanban.side.detail.reply_placeholder')"
                @keydown.ctrl.enter.prevent="submitReply"
              ></textarea>
            </label>
            <label class="side-check">
              <input v-model="notifyAgent" type="checkbox" />
              <span>{{ $t('agile.modules.kanban.side.detail.notify_agent') }}</span>
            </label>
            <div v-if="store.saveError" class="side-alert side-alert--error" role="alert">
              <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
              {{ store.saveError }}
            </div>
            <button type="submit" class="side-button side-button--primary" :disabled="store.saving || !replyText.trim()">
              <i class="fa-solid" :class="store.saving ? 'fa-spinner fa-spin' : 'fa-paper-plane'" aria-hidden="true"></i>
              {{ store.saving
                ? $t('agile.modules.kanban.side.detail.sending')
                : $t('agile.modules.kanban.side.detail.send') }}
            </button>
          </form>
        </section>

        <section class="events">
          <div class="comments__head">
            <h3>{{ $t('agile.modules.kanban.side.detail.events') }}</h3>
            <span>{{ store.selectedItem.events.length }}</span>
          </div>
          <p v-if="!store.selectedItem.events.length" class="muted">
            {{ $t('agile.modules.kanban.side.detail.no_events') }}
          </p>
          <ol v-else class="event-list">
            <li v-for="event in store.selectedItem.events" :key="event.event_id" class="event-row">
              <span class="event-row__dot"></span>
              <div class="event-row__body">
                <strong>
                  {{ $t(`agile.modules.kanban.event_types.${event.event_type}`) }}
                  <small>· {{ authorName(event.actor) }} · {{ formatTime(event.created_at) }}</small>
                </strong>
                <code v-if="eventDetail(event)">{{ eventDetail(event) }}</code>
              </div>
            </li>
          </ol>
        </section>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { usePanelStore } from '@/core/classic/modules/modulePanel/stores/panelStore.ts'
import { useKanbanStore } from '@/features/agile/modules/kanban/stores/kanbanStore.ts'
import type {
  KanbanAgent,
  KanbanAgentDraft,
  KanbanEvent,
  KanbanProvider,
  KanbanStatus,
} from '@/features/agile/modules/kanban/definitions/kanbanTypes.ts'
import {
  authorLabel,
  formatKanbanTime,
  parseKanbanTags,
} from '@/features/agile/modules/kanban/utils/kanbanFormat.ts'
import KanbanAgentEditor from '@/features/agile/modules/kanban/components/KanbanAgentEditor.vue'
import MarkdownView from '@/features/deepseek_harness/modules/harness_guide/components/MarkdownView.vue'

const panelStore = usePanelStore()
const store = useKanbanStore()
const { t } = useI18n()

const replyText = ref('')
const notifyAgent = ref(true)

const sortedLanes = computed(() => [...store.lanes].sort((left, right) => left.order - right.order))
const scopeDisplay = computed(() => store.scope?.display || t('agile.modules.kanban.scope_types.generic'))

function getContext() {
  const planId = Number.parseInt(panelStore.activePanel.split('_')[1])
  const moduleId = Number.parseInt(panelStore.activeModuleId)
  return { planId, moduleId }
}

onMounted(async () => {
  const { planId, moduleId } = getContext()
  store.setContext(planId, moduleId)
  await store.initialize()
})

function formatTime(value: string | null | undefined): string {
  return formatKanbanTime(value)
}

function tagsOf(tags: string): string[] {
  return parseKanbanTags(tags)
}

function authorName(author: string): string {
  return authorLabel(author, t, store.aiAgents)
}

function eventDetail(event: KanbanEvent): string {
  try {
    const text = JSON.stringify(event.detail)
    if (!text || text === '{}') return ''
    return text.length > 220 ? `${text.slice(0, 220)}…` : text
  } catch {
    return ''
  }
}

async function submitForm() {
  await store.saveForm()
}

function handleStatusChange(event: Event) {
  const status = (event.target as HTMLSelectElement).value as KanbanStatus
  if (store.selectedItemId !== null) {
    void store.moveItem(store.selectedItemId, status)
  }
}

function handleAssignChange(event: Event) {
  const identity = (event.target as HTMLSelectElement).value
  void store.assignAgent(identity)
}

async function submitReply() {
  if (!replyText.value.trim() || store.saving) return
  const ok = await store.addComment(replyText.value, notifyAgent.value)
  if (ok) {
    replyText.value = ''
    notifyAgent.value = true
  }
}

function retryDetail() {
  if (store.selectedItemId !== null) {
    void store.selectItem(store.selectedItemId)
  } else {
    store.startHome()
  }
}

function onAgentDraft(value: KanbanAgentDraft) {
  store.updateAgentDraft(value)
}

function onTransferTargetChange(event: Event) {
  const target = event.target as HTMLSelectElement | null
  if (target) store.setTransferTarget(target.value)
}

async function saveSettings() {
  await store.saveSettings()
}

function removeProvider(provider: KanbanProvider) {
  if (!window.confirm(t('agile.modules.kanban.side.settings.providers.delete_confirm', { name: provider.name }))) return
  void store.deleteProvider(provider.provider_id)
}

function removeAgent(agent: KanbanAgent) {
  if (!window.confirm(t('agile.modules.kanban.side.settings.agents.delete_confirm', { name: agent.name || agent.identity }))) return
  void store.deleteAgent(agent.agent_id)
}

watch(
  () => store.selectedItemId,
  () => {
    replyText.value = ''
    notifyAgent.value = true
  },
)
</script>

<style scoped lang="scss">
.kanban-side {
  --side-accent: #5b5bd6;
  --side-accent-deep: #2b2b7a;
  --side-muted: #64708a;
  --side-line: color-mix(in srgb, var(--color-border) 82%, transparent);

  min-width: 0;
  color: var(--color-text);

  :deep(.markdown-body) {
    font-size: 0.82rem;
    line-height: 1.7;
  }
}

.side-head {
  margin-bottom: 0.9rem;

  &__row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.8rem;
  }

  &__eyebrow {
    margin: 0 0 0.35rem;
    color: var(--side-accent);
    font-size: 0.62rem;
    font-weight: 800;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }

  h2 {
    margin: 0.35rem 0 0;
    color: var(--color-heading);
    font-size: 1.1rem;
    line-height: 1.35;
    letter-spacing: -0.02em;
  }

  p:last-child {
    margin: 0.45rem 0 0;
    color: var(--color-text);
    opacity: 0.68;
    font-size: 0.72rem;
    line-height: 1.6;
  }

  &--detail {
    margin-bottom: 0.6rem;
  }
}

.back-button {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  padding: 0;
  border: 0;
  color: var(--side-muted);
  background: transparent;
  font: inherit;
  font-size: 0.68rem;
  cursor: pointer;

  &:hover {
    color: var(--side-accent);
  }
}

.scope-box {
  display: grid;
  gap: 0.15rem;
  margin-bottom: 0.65rem;
  padding: 0.55rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.55rem;
  background: color-mix(in srgb, #e6e6ff 38%, var(--color-background-soft));

  &__label {
    color: var(--side-muted);
    font-size: 0.58rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
  }

  strong {
    color: var(--side-accent-deep);
    font-size: 0.74rem;
  }

  small {
    color: var(--side-muted);
    font-size: 0.6rem;
  }
}

.mini-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.45rem;
  margin-bottom: 0.65rem;
}

.mini-stat {
  padding: 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.55rem;
  background: color-mix(in srgb, var(--color-background-soft) 75%, transparent);

  strong {
    display: block;
    color: var(--color-heading);
    font-size: 1rem;
    line-height: 1.1;
  }

  span {
    display: block;
    margin-top: 0.2rem;
    color: var(--side-muted);
    font-size: 0.58rem;
    line-height: 1.35;
  }

  &--agent strong {
    color: #ae6a0a;
  }
}

.home-actions,
.form-actions,
.inline-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.8rem;
}

.detail-actions {
  display: flex;
  gap: 0.35rem;
  flex-wrap: wrap;
}

.side-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  padding: 0.45rem 0.65rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.68rem;
  font-weight: 700;
  cursor: pointer;

  &:disabled {
    cursor: not-allowed;
    opacity: 0.55;
  }

  &--primary {
    color: #ffffff;
    border-color: #4b4bc4;
    background: linear-gradient(135deg, #4040a8 0%, #6a5cd6 100%);
  }

  &--small {
    padding: 0.28rem 0.45rem;
    font-size: 0.62rem;
  }
}

.mini-button {
  padding: 0.25rem 0.45rem;
  border: 1px solid var(--side-line);
  border-radius: 0.4rem;
  color: var(--color-text);
  background: transparent;
  font: inherit;
  font-size: 0.62rem;
  cursor: pointer;

  &--danger {
    color: #a13f3f;
    border-color: rgb(190 72 72 / 35%);
  }
}

.queue-section,
.settings-section,
.transfer-section {
  padding: 0.7rem 0;
  border-top: 1px solid var(--side-line);

  h3 {
    margin: 0 0 0.35rem;
    color: var(--color-heading);
    font-size: 0.78rem;
  }
}

.settings-section {
  display: grid;
  gap: 0.55rem;
}

.queue-section__head,
.section-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.25rem;

  h3 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.78rem;
  }
}

.queue-section__head > span {
  display: inline-grid;
  place-items: center;
  min-width: 1.1rem;
  height: 1.1rem;
  border-radius: 999px;
  color: var(--side-accent-deep);
  background: #e1e1ff;
  font-size: 0.56rem;
  font-weight: 800;
}

.queue-section__hint,
.hint {
  margin: 0 0 0.35rem;
  color: var(--side-muted);
  font-size: 0.63rem;
  line-height: 1.45;
}

.queue-list,
.transfer-items,
.agent-cards,
.provider-list,
.transfer-audit-list {
  display: grid;
  gap: 0.4rem;
}

.queue-item {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  width: 100%;
  padding: 0.45rem 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  color: inherit;
  background: color-mix(in srgb, var(--color-background) 65%, transparent);
  text-align: left;
  cursor: pointer;

  &:hover {
    border-color: color-mix(in srgb, var(--side-accent) 38%, var(--side-line));
    background: var(--color-background);
  }

  &__priority {
    width: 0.35rem;
    height: 1.4rem;
    flex: 0 0 auto;
    border-radius: 999px;
    background: #b6c3cd;

    &.priority--high,
    &.priority--urgent {
      background: #dda03b;
    }
  }

  &__body {
    min-width: 0;
    flex: 1;

    strong {
      display: block;
      overflow: hidden;
      color: var(--color-heading);
      font-size: 0.68rem;
      font-weight: 700;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    small {
      display: block;
      margin-top: 0.15rem;
      overflow: hidden;
      color: var(--side-muted);
      font-size: 0.57rem;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  > i {
    color: var(--side-muted);
    font-size: 0.56rem;
  }
}

.queue-empty {
  margin: 0;
  padding: 0.45rem 0.5rem;
  border: 1px dashed var(--side-line);
  border-radius: 0.45rem;
  color: var(--side-muted);
  font-size: 0.63rem;
}

.global-note {
  display: flex;
  align-items: flex-start;
  gap: 0.35rem;
  margin: 0.8rem 0 0;
  padding-top: 0.65rem;
  border-top: 1px solid var(--side-line);
  color: var(--side-muted);
  font-size: 0.6rem;
  line-height: 1.5;

  i {
    margin-top: 0.12rem;
    color: var(--side-accent);
  }
}

.side-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  min-height: 9rem;
  color: var(--side-muted);
  font-size: 0.72rem;
  text-align: center;

  &--error {
    color: #b65b5b;
  }

  p {
    margin: 0;
  }

  i {
    font-size: 1.2rem;
  }
}

.spinner {
  width: 0.85rem;
  height: 0.85rem;
  border: 2px solid color-mix(in srgb, var(--side-accent) 25%, transparent);
  border-top-color: var(--side-accent);
  border-radius: 50%;
  animation: side-spin 0.8s linear infinite;
}

@keyframes side-spin {
  to {
    transform: rotate(360deg);
  }
}

.side-form {
  display: grid;
  gap: 0.6rem;

  .side-head {
    margin-bottom: 0.2rem;
  }
}

.side-field {
  display: grid;
  gap: 0.3rem;
  min-width: 0;
  color: var(--side-muted);
  font-size: 0.67rem;

  > span {
    color: var(--color-heading);
    font-weight: 700;

    em {
      color: #c75a5a;
      font-style: normal;
    }
  }

  input,
  textarea,
  select {
    width: 100%;
    min-width: 0;
    padding: 0.45rem 0.5rem;
    border: 1px solid var(--side-line);
    border-radius: 0.45rem;
    outline: none;
    color: var(--color-text);
    background: var(--color-background);
    font: inherit;
    font-size: 0.7rem;
    line-height: 1.5;
    box-sizing: border-box;

    &:focus {
      border-color: var(--side-accent);
      box-shadow: 0 0 0 3px rgb(91 91 214 / 12%);
    }
  }

  textarea {
    resize: vertical;
  }

  &--inline {
    grid-template-columns: max-content minmax(0, 1fr);
    align-items: center;
    gap: 0.4rem;

    select {
      padding-top: 0.3rem;
      padding-bottom: 0.3rem;
    }
  }
}

.side-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
}

.side-check {
  display: flex;
  align-items: flex-start;
  gap: 0.4rem;
  color: var(--color-text);
  font-size: 0.68rem;
  line-height: 1.5;
  cursor: pointer;

  input {
    margin-top: 0.15rem;
    accent-color: var(--side-accent);
  }

  small {
    display: block;
    margin-top: 0.1rem;
    color: var(--side-muted);
    font-size: 0.6rem;
    line-height: 1.4;
  }
}

.side-alert {
  display: flex;
  align-items: flex-start;
  gap: 0.35rem;
  padding: 0.45rem 0.55rem;
  border-radius: 0.45rem;
  font-size: 0.66rem;
  line-height: 1.5;

  &--error {
    color: #a13f3f;
    background: rgb(189 74 74 / 10%);
    border: 1px solid rgb(189 74 74 / 20%);
  }
}

.scope-lock {
  display: grid;
  gap: 0.2rem;
  padding: 0.55rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-background-soft) 70%, transparent);

  strong {
    color: var(--side-accent-deep);
    font-size: 0.72rem;
  }

  small {
    color: var(--side-muted);
    font-size: 0.6rem;
    line-height: 1.45;
  }
}

.saved-note {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  color: #1f7a52;
  font-size: 0.64rem;
}

.provider-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.45rem 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;

  &__body {
    display: grid;
    gap: 0.15rem;
    min-width: 0;

    strong {
      color: var(--color-heading);
      font-size: 0.68rem;

      small {
        color: var(--side-muted);
        font-weight: 400;
      }
    }
  }

  &__versions {
    color: var(--side-muted);
    font-size: 0.58rem;
    word-break: break-word;
  }

  &__actions {
    display: flex;
    gap: 0.3rem;
    flex: 0 0 auto;
  }
}

.provider-form,
.agent-form {
  display: grid;
  gap: 0.5rem;
  padding: 0.6rem;
  border: 1px dashed var(--side-line);
  border-radius: 0.55rem;

  h4 {
    margin: 0;
    color: var(--color-heading);
    font-size: 0.7rem;
  }
}

.agent-card {
  display: grid;
  gap: 0.3rem;
  padding: 0.55rem;
  border: 1px solid var(--side-line);
  border-radius: 0.55rem;
  background: color-mix(in srgb, var(--color-background) 70%, transparent);

  &__head {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 0.4rem;

    strong {
      color: var(--color-heading);
      font-size: 0.72rem;
    }
  }

  &__identity {
    margin-left: 0.3rem;
    color: var(--side-muted);
    font-size: 0.6rem;
  }

  &__badges {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    justify-content: flex-end;
  }

  &__meta {
    margin: 0;
    color: var(--side-muted);
    font-size: 0.6rem;
  }

  &__prompt {
    margin: 0;
    color: var(--color-text);
    font-size: 0.63rem;
    line-height: 1.5;
    opacity: 0.8;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  &__ref {
    margin: 0;
    color: var(--side-muted);
    font-size: 0.58rem;
    font-family: 'Cascadia Code', Consolas, monospace;
  }
}

.badge {
  display: inline-flex;
  align-items: center;
  padding: 0.12rem 0.36rem;
  border-radius: 999px;
  font-size: 0.55rem;
  font-weight: 700;
  color: var(--side-muted);
  background: color-mix(in srgb, var(--color-background-mute) 75%, transparent);

  &--harness {
    color: #8b5a0a;
    background: rgb(212 154 50 / 15%);
  }

  &--api {
    color: #1b6a91;
    background: rgb(58 143 193 / 13%);
  }

  &--default {
    color: #2b2b7a;
    background: #e1e1ff;
  }

  &--disabled {
    color: #a13f3f;
    background: rgb(189 74 74 / 12%);
  }
}

.transfer-item {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  padding: 0.45rem 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  cursor: pointer;

  input {
    margin-top: 0.2rem;
    accent-color: var(--side-accent);
  }

  &__body {
    display: grid;
    gap: 0.12rem;
    min-width: 0;

    strong {
      color: var(--color-heading);
      font-size: 0.68rem;
    }

    small {
      color: var(--side-muted);
      font-size: 0.58rem;
    }
  }
}

.side-select {
  width: 100%;
  padding: 0.45rem 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.45rem;
  color: var(--color-text);
  background: var(--color-background);
  font: inherit;
  font-size: 0.68rem;
}

.transfer-result {
  display: grid;
  gap: 0.5rem;
  padding: 0.65rem;
  border: 1px solid rgb(52 150 108 / 30%);
  border-radius: 0.6rem;
  background: rgb(52 150 108 / 7%);

  h3 {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    margin: 0;
    color: #1f7a52;
    font-size: 0.8rem;
  }

  p {
    margin: 0;
    font-size: 0.68rem;
    line-height: 1.55;
  }

  &__list {
    margin: 0;
    padding-left: 1rem;
    display: grid;
    gap: 0.3rem;

    li {
      font-size: 0.64rem;
      line-height: 1.45;
    }

    small {
      display: block;
      color: var(--side-muted);
      font-size: 0.58rem;
    }
  }
}

.warning-note {
  color: #8b5a0a;
}

.transfer-audit {
  padding: 0.45rem 0.5rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.4rem;

    strong {
      color: var(--color-heading);
      font-size: 0.66rem;
    }
  }

  &__route {
    margin: 0.25rem 0 0;
    color: var(--color-text);
    font-size: 0.62rem;
    line-height: 1.45;

    i {
      color: var(--side-accent);
      margin: 0 0.15rem;
      font-size: 0.55rem;
    }
  }

  &__meta {
    margin: 0.2rem 0 0;
    color: var(--side-muted);
    font-size: 0.58rem;
  }
}

.badge--move {
  color: #8b5a0a;
  background: rgb(212 154 50 / 15%);
}

.badge--copy {
  color: #1b6a91;
  background: rgb(58 143 193 / 13%);
}

.detail-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin-bottom: 0.35rem;
}

.detail-badge {
  display: inline-flex;
  padding: 0.18rem 0.4rem;
  border-radius: 0.3rem;
  color: var(--side-muted);
  background: color-mix(in srgb, var(--color-background-mute) 72%, transparent);
  font-size: 0.58rem;
  font-weight: 700;

  &.kind-badge {
    color: var(--side-accent-deep);
    background: color-mix(in srgb, #e1e1ff 70%, transparent);
  }

  &.is-agent {
    color: #9b5d08;
    background: rgb(225 162 59 / 14%);
  }
}

.detail-header {
  h2 {
    margin: 0;
    color: var(--color-heading);
    font-size: 1.05rem;
    line-height: 1.4;
    letter-spacing: -0.015em;
  }
}

.detail-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin: 0.45rem 0 0;
  color: var(--side-muted);
  font-size: 0.6rem;
}

.detail-controls {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.45rem;
  margin: 0.75rem 0;
  padding: 0.55rem 0.6rem;
  border: 1px solid var(--side-line);
  border-radius: 0.55rem;
  background: color-mix(in srgb, var(--color-background-soft) 70%, transparent);
}

.detail-waiting {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.2rem 0.4rem;
  border-radius: 999px;
  font-size: 0.58rem;
  font-weight: 700;

  &.waiting--agent {
    color: #96570b;
    background: rgb(221 159 57 / 14%);
  }

  &.waiting--human {
    color: #1b6a91;
    background: rgb(58 143 193 / 12%);
  }
}

.source-box {
  display: grid;
  gap: 0.2rem;
  margin: 0.5rem 0;
  padding: 0.5rem 0.55rem;
  border: 1px dashed var(--side-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, #f3dfba 22%, var(--color-background));

  strong {
    color: #8b5a0a;
    font-size: 0.62rem;
  }

  span {
    color: var(--side-muted);
    font-size: 0.62rem;
    line-height: 1.45;
  }
}

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem;
  margin: 0.55rem 0;

  span {
    padding: 0.12rem 0.34rem;
    border-radius: 0.3rem;
    color: var(--side-accent-deep);
    background: color-mix(in srgb, #e1e1ff 72%, transparent);
    font-size: 0.58rem;
  }
}

.detail-body {
  margin-top: 0.6rem;
  padding: 0.15rem 0;
}

.muted {
  margin: 0;
  color: var(--side-muted);
  font-size: 0.68rem;
}

.comments,
.events {
  margin-top: 0.85rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--side-line);

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 0.45rem;

    h3 {
      margin: 0;
      color: var(--color-heading);
      font-size: 0.78rem;
    }

    span {
      display: inline-grid;
      place-items: center;
      min-width: 1.1rem;
      height: 1.1rem;
      border-radius: 999px;
      color: var(--side-accent-deep);
      background: #e1e1ff;
      font-size: 0.56rem;
      font-weight: 800;
    }
  }
}

.comment-list {
  display: grid;
  gap: 0.45rem;
  margin-bottom: 0.65rem;
}

.comment {
  padding: 0.5rem 0.55rem;
  border: 1px solid var(--side-line);
  border-radius: 0.5rem;
  background: color-mix(in srgb, var(--color-background) 65%, transparent);

  &--agent {
    border-color: color-mix(in srgb, #d49a32 32%, var(--side-line));
    background: color-mix(in srgb, #f3dfba 30%, var(--color-background));
  }

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.4rem;
    margin-bottom: 0.25rem;

    time {
      color: var(--side-muted);
      font-size: 0.55rem;
    }
  }

  &__author {
    display: inline-flex;
    align-items: center;
    gap: 0.25rem;
    color: var(--color-heading);
    font-size: 0.62rem;
    font-weight: 700;

    i {
      color: var(--side-accent);
      font-size: 0.58rem;
    }
  }

  p {
    margin: 0;
    color: var(--color-text);
    font-size: 0.68rem;
    line-height: 1.55;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
}

.reply-form {
  display: grid;
  gap: 0.45rem;
  margin-top: 0.65rem;
}

.event-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 0.4rem;
}

.event-row {
  display: flex;
  gap: 0.4rem;

  &__dot {
    width: 0.4rem;
    height: 0.4rem;
    margin-top: 0.25rem;
    flex: 0 0 auto;
    border-radius: 50%;
    background: var(--side-accent);
  }

  &__body {
    display: grid;
    gap: 0.15rem;
    min-width: 0;

    strong {
      color: var(--color-heading);
      font-size: 0.62rem;

      small {
        color: var(--side-muted);
        font-weight: 400;
      }
    }

    code {
      color: var(--side-muted);
      font-size: 0.56rem;
      line-height: 1.4;
      word-break: break-word;
    }
  }
}

@media (max-width: 600px) {
  .side-grid {
    grid-template-columns: 1fr;
  }
}
</style>
