<template>
  <div class="board-side">
    <!-- Collaboration home -->
    <template v-if="store.subMode === 'home'">
      <header class="side-head">
        <p class="side-head__eyebrow">{{ $t('deepseek_harness.modules.harness_board.side.home.eyebrow') }}</p>
        <h2>{{ $t('deepseek_harness.modules.harness_board.side.home.title') }}</h2>
        <p>{{ $t('deepseek_harness.modules.harness_board.side.home.subtitle') }}</p>
      </header>

      <div class="mini-stats">
        <div class="mini-stat mini-stat--agent">
          <strong>{{ store.summary?.by_waiting.agent ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.needs_agent') }}</span>
        </div>
        <div class="mini-stat">
          <strong>{{ store.summary?.by_waiting.human ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.needs_human') }}</span>
        </div>
        <div class="mini-stat">
          <strong>{{ store.summary?.deepseek_ideas ?? 0 }}</strong>
          <span>{{ $t('deepseek_harness.modules.harness_board.main.stats.ideas') }}</span>
        </div>
      </div>

      <div class="home-actions">
        <button type="button" class="side-button side-button--primary" @click="store.startNew()">
          <i class="fa-solid fa-plus" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.home.new') }}
        </button>
        <button type="button" class="side-button" @click="store.startProtocol()">
          <i class="fa-solid fa-robot" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.home.protocol') }}
        </button>
        <button type="button" class="side-button" @click="store.startTransfer()">
          <i class="fa-solid fa-right-left" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.home.transfer') }}
        </button>
      </div>

      <section class="queue-section">
        <div class="queue-section__head">
          <h3>{{ $t('deepseek_harness.modules.harness_board.side.home.queues.agent.title') }}</h3>
          <span>{{ store.agentQueue.length }}</span>
        </div>
        <p class="queue-section__hint">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.agent.hint') }}</p>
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
                {{ $t(`deepseek_harness.modules.harness_board.main.kinds.${item.kind}`) }}
                ·
                {{ authorName(item.author) }}
              </small>
            </span>
            <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
          </button>
        </div>
        <p v-else class="queue-empty">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.empty') }}</p>
      </section>

      <section class="queue-section">
        <div class="queue-section__head">
          <h3>{{ $t('deepseek_harness.modules.harness_board.side.home.queues.human.title') }}</h3>
          <span>{{ store.humanQueue.length }}</span>
        </div>
        <p class="queue-section__hint">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.human.hint') }}</p>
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
                {{ $t(`deepseek_harness.modules.harness_board.main.kinds.${item.kind}`) }}
                ·
                {{ authorName(item.author) }}
              </small>
            </span>
            <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
          </button>
        </div>
        <p v-else class="queue-empty">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.empty') }}</p>
      </section>

      <section class="queue-section">
        <div class="queue-section__head">
          <h3>{{ $t('deepseek_harness.modules.harness_board.side.home.queues.ideas.title') }}</h3>
          <span>{{ store.myIdeas.length }}</span>
        </div>
        <p class="queue-section__hint">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.ideas.hint') }}</p>
        <div v-if="store.myIdeas.length" class="queue-list">
          <button
            v-for="item in store.myIdeas"
            :key="item.item_id"
            type="button"
            class="queue-item"
            @click="store.selectItem(item.item_id)"
          >
            <span class="queue-item__priority" :class="`priority--${item.priority}`"></span>
            <span class="queue-item__body">
              <strong>{{ item.title }}</strong>
              <small>
                {{ authorName(item.author) }}
                ·
                {{ formatTime(item.created_at) }}
              </small>
            </span>
            <i class="fa-solid fa-chevron-right" aria-hidden="true"></i>
          </button>
        </div>
        <p v-else class="queue-empty">{{ $t('deepseek_harness.modules.harness_board.side.home.queues.ideas.empty') }}</p>
      </section>

      <p class="global-note">
        <i class="fa-solid fa-database" aria-hidden="true"></i>
        {{ $t('deepseek_harness.modules.harness_board.side.home.global_note') }}
      </p>
    </template>

    <!-- Protocol -->
    <template v-else-if="store.subMode === 'protocol'">
      <div class="side-head">
        <button type="button" class="back-button" @click="store.cancelProtocol()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.protocol.back') }}
        </button>
        <p class="side-head__eyebrow">{{ $t('deepseek_harness.modules.harness_board.side.protocol.eyebrow') }}</p>
        <h2>{{ store.protocol?.title || $t('deepseek_harness.modules.harness_board.side.protocol.title') }}</h2>
        <p>
          {{ $t('deepseek_harness.modules.harness_board.side.protocol.subtitle', { version: store.protocol?.version || '-' }) }}
        </p>
      </div>

      <div v-if="store.protocolLoading" class="side-state">
        <span class="spinner" aria-hidden="true"></span>
        {{ $t('deepseek_harness.modules.harness_board.side.protocol.loading') }}
      </div>
      <div v-else-if="store.protocolError" class="side-state side-state--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <p>{{ store.protocolError }}</p>
        <button type="button" class="side-button" @click="store.loadProtocol()">
          {{ $t('deepseek_harness.modules.harness_board.common.retry') }}
        </button>
      </div>
      <div v-else-if="store.protocol" class="protocol-body">
        <MarkdownView :markdown="store.protocol.content" />
      </div>
    </template>

    <!-- Transfer -->
    <template v-else-if="store.subMode === 'transfer'">
      <div class="side-head">
        <button type="button" class="back-button" @click="store.cancelTransfer()">
          <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.transfer.back') }}
        </button>
        <p class="side-head__eyebrow">{{ $t('deepseek_harness.modules.harness_board.side.transfer.eyebrow') }}</p>
        <h2>{{ $t('deepseek_harness.modules.harness_board.side.transfer.title') }}</h2>
        <p>{{ $t('deepseek_harness.modules.harness_board.side.transfer.subtitle') }}</p>
      </div>

      <div v-if="store.transferResult" class="transfer-result">
        <h3>
          <i class="fa-solid fa-circle-check" aria-hidden="true"></i>
          {{ $t('deepseek_harness.modules.harness_board.side.transfer.result_title') }}
        </h3>
        <p>
          {{ $t('deepseek_harness.modules.harness_board.side.transfer.result_summary', {
            count: store.transferResult.count,
            mode: store.transferResult.mode === 'move'
              ? $t('deepseek_harness.modules.harness_board.side.transfer.move')
              : $t('deepseek_harness.modules.harness_board.side.transfer.copy'),
          }) }}
        </p>
        <p v-if="store.transferResult.downgraded_count" class="transfer-warning">
          {{ $t('deepseek_harness.modules.harness_board.side.transfer.downgraded', {
            count: store.transferResult.downgraded_count,
          }) }}
        </p>
        <ul class="transfer-result__list">
          <li v-for="entry in store.transferResult.items" :key="entry.target_item_id">
            <strong>{{ entry.title }}</strong>
            <small>#{{ entry.source_item_id }} → #{{ entry.target_item_id }}</small>
          </li>
        </ul>
        <div class="home-actions">
          <button type="button" class="side-button side-button--primary" @click="store.startHome()">
            {{ $t('deepseek_harness.modules.harness_board.side.transfer.done') }}
          </button>
          <button type="button" class="side-button" @click="store.startTransfer()">
            {{ $t('deepseek_harness.modules.harness_board.side.transfer.again') }}
          </button>
        </div>
      </div>

      <template v-else>
        <div v-if="store.transferLoading" class="side-state">
          <span class="spinner" aria-hidden="true"></span>
          {{ $t('deepseek_harness.modules.harness_board.side.transfer.loading') }}
        </div>
        <template v-else>
          <section class="queue-section">
            <div class="queue-section__head">
              <h3>{{ $t('deepseek_harness.modules.harness_board.side.transfer.items_title') }}</h3>
              <span>{{ store.transferSelectedIds.length }} / {{ store.items.length }}</span>
            </div>
            <div v-if="store.items.length" class="transfer-items">
              <label v-for="item in store.items" :key="item.item_id" class="transfer-item">
                <input
                  type="checkbox"
                  :checked="store.transferSelectedIds.includes(item.item_id)"
                  @change="store.toggleTransferItem(item.item_id)"
                />
                <span class="transfer-item__body">
                  <strong>{{ item.title }}</strong>
                  <small>
                    #{{ item.item_id }} · {{ $t(`deepseek_harness.modules.harness_board.main.kinds.${item.kind}`) }}
                    · {{ authorName(item.author) }}
                    · {{ $t(`deepseek_harness.modules.harness_board.main.waiting.${item.waiting_on}`) }}
                  </small>
                </span>
              </label>
            </div>
            <p v-else class="queue-empty">{{ $t('deepseek_harness.modules.harness_board.side.transfer.no_items') }}</p>
          </section>

          <section class="queue-section">
            <div class="queue-section__head">
              <h3>{{ $t('deepseek_harness.modules.harness_board.side.transfer.target_title') }}</h3>
            </div>
            <p v-if="!store.transferTargets.length" class="queue-empty">
              {{ $t('deepseek_harness.modules.harness_board.side.transfer.no_targets') }}
            </p>
            <select
              v-else
              class="transfer-select"
              :value="store.transferTargetKey"
              @change="onTransferTargetChange"
            >
              <option
                v-for="target in store.transferTargets"
                :key="`${target.kind}:${target.board_id ?? 'harness'}`"
                :value="target.kind === 'harness_board' ? 'harness_board' : `kanban:${target.board_id}`"
              >
                {{ target.name }}
                <template v-if="target.kind === 'kanban' && target.plan_name && target.module_name">
                  · {{ $t('deepseek_harness.modules.harness_board.side.transfer.location', {
                    plan: target.plan_name,
                    module: target.module_name,
                  }) }}
                </template>
                · {{ target.scope_display || $t('deepseek_harness.modules.harness_board.side.transfer.generic_scope') }} · {{ target.item_count }}
              </option>
            </select>
          </section>

          <section class="queue-section">
            <div class="queue-section__head">
              <h3>{{ $t('deepseek_harness.modules.harness_board.side.transfer.mode_title') }}</h3>
            </div>
            <label class="side-check">
              <input
                type="radio"
                name="harness-transfer-mode"
                value="copy"
                :checked="store.transferMode === 'copy'"
                @change="store.setTransferMode('copy')"
              />
              <span>
                {{ $t('deepseek_harness.modules.harness_board.side.transfer.copy') }}
                <small>{{ $t('deepseek_harness.modules.harness_board.side.transfer.copy_hint') }}</small>
              </span>
            </label>
            <label class="side-check">
              <input
                type="radio"
                name="harness-transfer-mode"
                value="move"
                :checked="store.transferMode === 'move'"
                @change="store.setTransferMode('move')"
              />
              <span>
                {{ $t('deepseek_harness.modules.harness_board.side.transfer.move') }}
                <small>{{ $t('deepseek_harness.modules.harness_board.side.transfer.move_hint') }}</small>
              </span>
            </label>
          </section>

          <div v-if="store.transferError" class="side-alert side-alert--error">{{ store.transferError }}</div>
          <div class="home-actions">
            <button
              type="button"
              class="side-button side-button--primary"
              :disabled="store.transferBusy || !store.transferSelectedIds.length || !store.transferTargetKey"
              @click="store.submitTransfer()"
            >
              <i class="fa-solid" :class="store.transferBusy ? 'fa-spinner fa-spin' : 'fa-right-left'" aria-hidden="true"></i>
              {{ store.transferBusy
                ? $t('deepseek_harness.modules.harness_board.side.transfer.submitting')
                : $t('deepseek_harness.modules.harness_board.side.transfer.submit') }}
            </button>
            <button type="button" class="side-button" @click="store.cancelTransfer()">
              {{ $t('deepseek_harness.modules.harness_board.side.form.cancel') }}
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
          {{ $t('deepseek_harness.modules.harness_board.side.form.back') }}
        </button>
        <p class="side-head__eyebrow">
          {{ store.subMode === 'new'
            ? $t('deepseek_harness.modules.harness_board.side.form.new_eyebrow')
            : $t('deepseek_harness.modules.harness_board.side.form.edit_eyebrow') }}
        </p>
        <h2>
          {{ store.subMode === 'new'
            ? $t('deepseek_harness.modules.harness_board.side.form.new_title')
            : $t('deepseek_harness.modules.harness_board.side.form.edit_title') }}
        </h2>
        <p>{{ $t('deepseek_harness.modules.harness_board.side.form.subtitle') }}</p>
      </header>

      <label class="side-field">
        <span>{{ $t('deepseek_harness.modules.harness_board.side.form.fields.title') }} <em>*</em></span>
        <input
          v-model="store.form.title"
          required
          maxlength="160"
          :placeholder="$t('deepseek_harness.modules.harness_board.side.form.title_placeholder')"
        />
      </label>

      <label class="side-field">
        <span>{{ $t('deepseek_harness.modules.harness_board.side.form.fields.body') }}</span>
        <textarea
          v-model="store.form.body"
          rows="8"
          maxlength="40000"
          :placeholder="$t('deepseek_harness.modules.harness_board.side.form.body_placeholder')"
        ></textarea>
      </label>

      <div class="side-grid">
        <label class="side-field">
          <span>{{ $t('deepseek_harness.modules.harness_board.side.form.fields.kind') }}</span>
          <select v-model="store.form.kind">
            <option v-for="kind in store.kinds" :key="kind.key" :value="kind.key">
              {{ $t(`deepseek_harness.modules.harness_board.main.kinds.${kind.key}`) }}
            </option>
          </select>
        </label>
        <label class="side-field">
          <span>{{ $t('deepseek_harness.modules.harness_board.side.form.fields.priority') }}</span>
          <select v-model="store.form.priority">
            <option v-for="priority in store.priorities" :key="priority.key" :value="priority.key">
              {{ $t(`deepseek_harness.modules.harness_board.main.priorities.${priority.key}`) }}
            </option>
          </select>
        </label>
      </div>

      <label class="side-field">
        <span>{{ $t('deepseek_harness.modules.harness_board.side.form.fields.tags') }}</span>
        <input
          v-model="store.form.tags"
          maxlength="300"
          :placeholder="$t('deepseek_harness.modules.harness_board.side.form.tags_placeholder')"
        />
      </label>

      <label v-if="store.subMode === 'new'" class="side-check">
        <input v-model="store.form.needsResponse" type="checkbox" />
        <span>
          {{ $t('deepseek_harness.modules.harness_board.side.form.needs_response') }}
          <small>{{ $t('deepseek_harness.modules.harness_board.side.form.needs_response_hint') }}</small>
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
            ? $t('deepseek_harness.modules.harness_board.side.form.saving')
            : $t('deepseek_harness.modules.harness_board.side.form.save') }}
        </button>
        <button type="button" class="side-button" @click="store.cancelForm()">
          {{ $t('deepseek_harness.modules.harness_board.side.form.cancel') }}
        </button>
      </div>
    </form>

    <!-- Item detail -->
    <template v-else>
      <div class="side-head side-head--detail">
        <div class="side-head__row">
          <button type="button" class="back-button" @click="store.startHome()">
            <i class="fa-solid fa-arrow-left" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_board.side.detail.back') }}
          </button>
          <button
            v-if="store.selectedItem"
            type="button"
            class="side-button side-button--small"
            @click="store.startTransfer([store.selectedItem.item_id])"
          >
            <i class="fa-solid fa-right-left" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_board.side.detail.transfer') }}
          </button>
          <button
            v-if="store.selectedItem"
            type="button"
            class="side-button side-button--small"
            @click="store.startEdit()"
          >
            <i class="fa-solid fa-pen" aria-hidden="true"></i>
            {{ $t('deepseek_harness.modules.harness_board.side.detail.edit') }}
          </button>
        </div>
      </div>

      <div v-if="store.detailLoading && !store.selectedItem" class="side-state">
        <span class="spinner" aria-hidden="true"></span>
        {{ $t('deepseek_harness.modules.harness_board.side.detail.loading') }}
      </div>
      <div v-else-if="store.detailError" class="side-state side-state--error">
        <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
        <p>{{ store.detailError }}</p>
        <button type="button" class="side-button" @click="retryDetail">
          {{ $t('deepseek_harness.modules.harness_board.common.retry') }}
        </button>
      </div>
      <template v-else-if="store.selectedItem">
        <div class="detail-header">
          <div class="detail-badges">
            <span class="detail-badge kind-badge">{{ $t(`deepseek_harness.modules.harness_board.main.kinds.${store.selectedItem.kind}`) }}</span>
            <span class="detail-badge">{{ $t(`deepseek_harness.modules.harness_board.main.priorities.${store.selectedItem.priority}`) }}</span>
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
            {{ $t('deepseek_harness.modules.harness_board.side.detail.updated', { time: formatTime(store.selectedItem.updated_at) }) }}
          </p>
        </div>

        <div class="detail-controls">
          <label class="side-field side-field--inline">
            <span>{{ $t('deepseek_harness.modules.harness_board.side.detail.move_label') }}</span>
            <select :value="store.selectedItem.status" @change="handleStatusChange">
              <option v-for="lane in sortedLanes" :key="lane.key" :value="lane.key">
                {{ $t(`deepseek_harness.modules.harness_board.main.lanes.${lane.key}`) }}
              </option>
            </select>
          </label>
          <span v-if="store.selectedItem.waiting_on !== 'none'" class="detail-waiting" :class="`waiting--${store.selectedItem.waiting_on}`">
            <i class="fa-solid fa-circle-dot" aria-hidden="true"></i>
            {{ $t(`deepseek_harness.modules.harness_board.main.waiting.${store.selectedItem.waiting_on}`) }}
          </span>
        </div>

        <div v-if="store.selectedItem.tags" class="detail-tags">
          <span v-for="tag in tagsOf(store.selectedItem.tags)" :key="tag">{{ tag }}</span>
        </div>

        <div v-if="store.selectedItem.source_board_kind" class="source-box">
          <strong>{{ $t('deepseek_harness.modules.harness_board.side.detail.source_title') }}</strong>
          <span>
            {{ store.selectedItem.source_board_name || store.selectedItem.source_board_kind }}
            #{{ store.selectedItem.source_item_id }}
            · {{ formatTime(store.selectedItem.imported_at) }}
          </span>
        </div>

        <section class="detail-body">
          <MarkdownView v-if="store.selectedItem.body" :markdown="store.selectedItem.body" />
          <p v-else class="muted">{{ $t('deepseek_harness.modules.harness_board.side.detail.no_body') }}</p>
        </section>

        <section class="comments">
          <div class="comments__head">
            <h3>{{ $t('deepseek_harness.modules.harness_board.side.detail.comments') }}</h3>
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
          <p v-else class="muted">{{ $t('deepseek_harness.modules.harness_board.side.detail.no_comments') }}</p>

          <form class="reply-form" @submit.prevent="submitReply">
            <label class="side-field">
              <span>{{ $t('deepseek_harness.modules.harness_board.side.detail.reply_label') }}</span>
              <textarea
                v-model="replyText"
                rows="4"
                maxlength="20000"
                :placeholder="$t('deepseek_harness.modules.harness_board.side.detail.reply_placeholder')"
                @keydown.ctrl.enter.prevent="submitReply"
              ></textarea>
            </label>
            <label class="side-check">
              <input v-model="notifyAgent" type="checkbox" />
              <span>{{ $t('deepseek_harness.modules.harness_board.side.detail.notify_agent') }}</span>
            </label>
            <div v-if="store.saveError" class="side-alert side-alert--error" role="alert">
              <i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>
              {{ store.saveError }}
            </div>
            <button type="submit" class="side-button side-button--primary" :disabled="store.saving || !replyText.trim()">
              <i class="fa-solid" :class="store.saving ? 'fa-spinner fa-spin' : 'fa-paper-plane'" aria-hidden="true"></i>
              {{ store.saving
                ? $t('deepseek_harness.modules.harness_board.side.detail.sending')
                : $t('deepseek_harness.modules.harness_board.side.detail.send') }}
            </button>
          </form>
        </section>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useHarnessBoardStore } from '@/features/deepseek_harness/modules/harness_board/stores/harnessBoardStore.ts'
import type { BoardStatus } from '@/features/deepseek_harness/modules/harness_board/definitions/harnessBoardTypes.ts'
import { formatBoardTime, parseBoardTags } from '@/features/deepseek_harness/modules/harness_board/utils/boardFormat.ts'
import MarkdownView from '@/features/deepseek_harness/modules/harness_guide/components/MarkdownView.vue'

const store = useHarnessBoardStore()
const { t } = useI18n()

function authorName(author: string): string {
  if (author === 'human') return t('deepseek_harness.modules.harness_board.main.authors.human')
  if (author === 'deepseek_harness') {
    return t('deepseek_harness.modules.harness_board.main.authors.deepseek_harness')
  }
  return author
}

const replyText = ref('')
const notifyAgent = ref(true)

const sortedLanes = computed(() => [...store.lanes].sort((left, right) => left.order - right.order))

function formatTime(value: string | null | undefined): string {
  return formatBoardTime(value)
}

function tagsOf(tags: string): string[] {
  return parseBoardTags(tags)
}

async function submitForm() {
  await store.saveForm()
}

function handleStatusChange(event: Event) {
  const status = (event.target as HTMLSelectElement).value as BoardStatus
  if (store.selectedItemId !== null) {
    void store.moveItem(store.selectedItemId, status)
  }
}

function onTransferTargetChange(event: Event) {
  const target = event.target as HTMLSelectElement | null
  if (target) store.setTransferTarget(target.value)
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

watch(
  () => store.selectedItemId,
  () => {
    replyText.value = ''
    notifyAgent.value = true
  },
)

onMounted(() => {
  void store.initialize()
})
</script>

<style scoped lang="scss">
.board-side {
  --side-accent: #167d85;
  --side-muted: #60758a;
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
.form-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-bottom: 0.8rem;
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
    border-color: #0f6f78;
    background: linear-gradient(135deg, #0f596f 0%, #168c87 100%);
  }

  &--small {
    padding: 0.28rem 0.45rem;
    font-size: 0.62rem;
  }
}

.queue-section {
  padding: 0.65rem 0;
  border-top: 1px solid var(--side-line);

  &__head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.2rem;

    h3 {
      margin: 0;
      color: var(--color-heading);
      font-size: 0.74rem;
    }

    > span {
      display: inline-grid;
      place-items: center;
      min-width: 1.1rem;
      height: 1.1rem;
      border-radius: 999px;
      color: #0e4b64;
      background: #d6f4ed;
      font-size: 0.56rem;
      font-weight: 800;
    }
  }

  &__hint {
    margin: 0 0 0.4rem;
    color: var(--side-muted);
    font-size: 0.63rem;
    line-height: 1.45;
  }
}

.queue-list {
  display: grid;
  gap: 0.35rem;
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
  min-height: 12rem;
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

.protocol-body {
  padding-top: 0.35rem;
  border-top: 1px solid var(--side-line);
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

    &:focus {
      border-color: #1c8a8c;
      box-shadow: 0 0 0 3px rgb(28 138 140 / 12%);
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
    accent-color: #1b8b8c;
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
    color: var(--side-accent);
    background: color-mix(in srgb, #c7f0ec 65%, transparent);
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

.detail-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem;
  margin: 0.55rem 0;

  span {
    padding: 0.12rem 0.34rem;
    border-radius: 0.3rem;
    color: #0e4b64;
    background: color-mix(in srgb, #c7f0ec 70%, transparent);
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

.comments {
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
      color: #0e4b64;
      background: #d6f4ed;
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

@media (max-width: 600px) {
  .side-grid {
    grid-template-columns: 1fr;
  }
}

@media (prefers-color-scheme: dark) {
  .board-side {
    --side-muted: #9bb0c3;
  }

  .queue-item {
    background: color-mix(in srgb, var(--color-background-soft) 70%, transparent);
  }

  .comment--agent {
    background: color-mix(in srgb, #5b431f 40%, var(--color-background));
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

.transfer-items {
  display: grid;
  gap: 0.4rem;
  margin-bottom: 0.5rem;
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

.transfer-select {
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
  margin-bottom: 0.6rem;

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

.transfer-warning {
  color: #8b5a0a;
}
</style>
