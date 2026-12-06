<template>
  <a-card class="stat-card" :body-style="{ padding: '18px 20px' }" :hoverable="clickable" @click="onClick">
    <div class="stat-row">
      <div class="stat-main">
        <div class="stat-label">{{ title }}</div>
        <div class="stat-value">
          <span v-if="prefix" class="stat-prefix">{{ prefix }}</span>
          {{ displayValue }}
          <span v-if="suffix" class="stat-suffix">{{ suffix }}</span>
        </div>
        <div v-if="hint" class="stat-hint">{{ hint }}</div>
      </div>
      <div v-if="icon" class="stat-icon" :class="`tone-${tone}`">
        <component :is="icon" />
      </div>
    </div>
  </a-card>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  title: { type: String, required: true },
  value: { type: [Number, String], default: 0 },
  prefix: { type: String, default: '' },
  suffix: { type: String, default: '' },
  hint: { type: String, default: '' },
  icon: { type: [Object, Function], default: null },
  tone: { type: String, default: 'blue' },
  clickable: { type: Boolean, default: false },
})

const emit = defineEmits(['click'])

const displayValue = computed(() => {
  if (typeof props.value === 'number') {
    return props.value.toLocaleString('zh-CN')
  }
  return props.value
})

function onClick() {
  if (props.clickable) emit('click')
}
</script>

<style scoped>
.stat-card {
  overflow: hidden;
  position: relative;
}

.stat-card::after {
  content: '';
  position: absolute;
  right: -30px;
  top: -40px;
  width: 110px;
  height: 110px;
  border-radius: 50%;
  background: var(--rm-primary-soft);
  opacity: 0.55;
  pointer-events: none;
}

.stat-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.stat-label {
  color: var(--rm-text-secondary);
  font-size: 13px;
  margin-bottom: 8px;
}

.stat-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
  color: var(--rm-text);
  letter-spacing: 0.3px;
}

.stat-prefix {
  font-size: 15px;
  font-weight: 500;
  margin-right: 2px;
}

.stat-suffix {
  font-size: 12px;
  font-weight: 400;
  color: var(--rm-text-muted);
  margin-left: 4px;
}

.stat-hint {
  margin-top: 8px;
  font-size: 12px;
  color: var(--rm-text-muted);
}

.stat-icon {
  width: 46px;
  height: 46px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 21px;
  color: #fff;
  z-index: 1;
  flex: 0 0 46px;
}

.tone-blue {
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  box-shadow: 0 8px 18px rgba(37, 99, 235, 0.3);
}
.tone-green {
  background: linear-gradient(135deg, #059669, #34d399);
  box-shadow: 0 8px 18px rgba(5, 150, 105, 0.28);
}
.tone-orange {
  background: linear-gradient(135deg, #ea580c, #fbbf24);
  box-shadow: 0 8px 18px rgba(234, 88, 12, 0.28);
}
.tone-red {
  background: linear-gradient(135deg, #dc2626, #fb7185);
  box-shadow: 0 8px 18px rgba(220, 38, 38, 0.28);
}
.tone-purple {
  background: linear-gradient(135deg, #7c3aed, #c084fc);
  box-shadow: 0 8px 18px rgba(124, 58, 237, 0.28);
}
</style>
