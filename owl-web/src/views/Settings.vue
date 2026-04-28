<template>
  <div class="settings-page">
    <div class="page-card">
      <el-tabs v-model="activeTab">
        <!-- 个人资料 -->
        <el-tab-pane label="个人资料" name="profile">
          <el-form ref="profileFormRef" :model="profileForm" label-position="top" style="max-width: 500px">
            <el-form-item label="用户名">
              <el-input :value="authStore.username" disabled />
            </el-form-item>
            <el-form-item label="昵称">
              <el-input v-model="profileForm.nickname" placeholder="设置昵称" />
            </el-form-item>
            <el-form-item label="邮箱">
              <el-input v-model="profileForm.email" placeholder="输入邮箱" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleUpdateProfile">保存修改</el-button>
            </el-form-item>
          </el-form>

          <el-divider>修改密码</el-divider>
          <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-position="top" style="max-width: 500px">
            <el-form-item label="当前密码" prop="old_password">
              <el-input v-model="pwdForm.old_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="新密码" prop="new_password">
              <el-input v-model="pwdForm.new_password" type="password" show-password />
            </el-form-item>
            <el-form-item label="确认新密码" prop="confirm_password">
              <el-input v-model="pwdForm.confirm_password" type="password" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleChangePassword">修改密码</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 推送设置 -->
        <el-tab-pane label="推送设置" name="push">
          <div class="push-list">
            <div v-for="channel in pushChannels" :key="channel.key" class="push-item">
              <div class="push-info">
                <span class="push-label">{{ channel.label }}</span>
                <span class="push-desc">{{ channel.desc }}</span>
              </div>
              <el-switch v-model="channel.enabled" @change="handlePushChange(channel)" />
              <div v-if="channel.enabled" class="push-config">
                <el-input v-for="field in channel.fields" :key="field.key" v-model="field.value" :placeholder="field.placeholder" :type="field.type || 'text'" style="margin-top: 8px" />
              </div>
            </div>
          </div>

          <el-divider />
          <h4>免打扰时段</h4>
          <div style="display: flex; gap: 8px; align-items: center; max-width: 400px">
            <el-time-select v-model="dndStart" placeholder="开始时间" :start="'00:00'" :step="'00:30'" :end="'23:30'" />
            <span>至</span>
            <el-time-select v-model="dndEnd" placeholder="结束时间" :start="'00:00'" :step="'00:30'" :end="'23:30'" />
          </div>
        </el-tab-pane>

        <!-- 采集配置 -->
        <el-tab-pane label="采集配置" name="collect">
          <el-form label-position="top" style="max-width: 500px">
            <el-form-item label="数据源">
              <el-select v-model="collectConfig.source" style="width: 100%">
                <el-option label="东方财富" value="eastmoney" />
                <el-option label="天天基金" value="tiantian" />
                <el-option label="自动选择" value="auto" />
              </el-select>
            </el-form-item>
            <el-form-item label="采集时间">
              <el-input v-model="collectConfig.time" placeholder="如 15:30" />
            </el-form-item>
            <el-form-item label="超时时间(秒)">
              <el-input-number v-model="collectConfig.timeout" :min="5" :max="120" />
            </el-form-item>
            <el-form-item label="重试次数">
              <el-input-number v-model="collectConfig.retries" :min="0" :max="5" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="handleSaveCollectConfig">保存配置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 主题偏好 -->
        <el-tab-pane label="主题偏好" name="theme">
          <h4>主题模式</h4>
          <el-radio-group v-model="themeMode" @change="handleThemeChange" style="margin: 12px 0">
            <el-radio-button value="light">亮色</el-radio-button>
            <el-radio-button value="dark">暗色</el-radio-button>
            <el-radio-button value="system">跟随系统</el-radio-button>
          </el-radio-group>

          <el-divider />
          <h4>涨跌配色</h4>
          <el-radio-group v-model="riseFallMode" @change="handleRiseFallChange" style="margin: 12px 0">
            <el-radio-button value="cn">红涨绿跌（中国市场）</el-radio-button>
            <el-radio-button value="intl">绿涨红跌（国际惯例）</el-radio-button>
          </el-radio-group>

          <div class="color-preview" style="margin-top: 16px">
            <span :style="{ color: 'var(--color-rise)' }">涨 ▲</span>
            <span :style="{ color: 'var(--color-fall)' }" style="margin-left: 16px">跌 ▼</span>
            <span style="color: var(--color-flat); margin-left: 16px">平 —</span>
          </div>
        </el-tab-pane>

        <!-- 关于 -->
        <el-tab-pane label="关于" name="about">
          <div class="about-section">
            <h3>Owl - 基金净值采集与分析系统</h3>
            <p>版本：v1.0.0</p>
            <p>技术栈：Vue 3 + TypeScript + Vite + Element Plus + ECharts</p>
            <p>后端：FastAPI + TA-Lib + PostgreSQL + Redis</p>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useThemeStore } from '@/stores/theme'
import { authApi } from '@/api/auth'
import { signalApi } from '@/api/signal'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'

const authStore = useAuthStore()
const themeStore = useThemeStore()

const activeTab = ref('profile')
const profileFormRef = ref<FormInstance>()
const pwdFormRef = ref<FormInstance>()

const profileForm = reactive({
  nickname: authStore.user?.nickname || '',
  email: authStore.user?.email || '',
})

const pwdForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

const validateConfirm = (_rule: any, value: string, callback: any) => {
  if (value !== pwdForm.new_password) {
    callback(new Error('两次输入密码不一致'))
  } else {
    callback()
  }
}

const pwdRules: FormRules = {
  old_password: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  new_password: [{ required: true, message: '请输入新密码', trigger: 'blur' }, { min: 6, message: '至少6位', trigger: 'blur' }],
  confirm_password: [{ required: true, message: '请确认新密码', trigger: 'blur' }, { validator: validateConfirm, trigger: 'blur' }],
}

const themeMode = ref(themeStore.themeMode)
const riseFallMode = ref(themeStore.riseFallMode)

const dndStart = ref('')
const dndEnd = ref('')

const collectConfig = reactive({
  source: 'auto',
  time: '15:30',
  timeout: 30,
  retries: 3,
})

const pushChannels = reactive([
  { key: 'in_app', label: '站内消息', desc: '系统内消息中心展示', enabled: true, fields: [] as any[] },
  { key: 'email', label: '邮件推送', desc: '信号触发时发送邮件', enabled: false, fields: [{ key: 'address', placeholder: '邮箱地址', value: '' }] },
  { key: 'wechat', label: '微信推送', desc: '通过Server酱/企业微信推送', enabled: false, fields: [{ key: 'key', placeholder: 'SCKEY / Webhook Key', value: '' }] },
  { key: 'dingtalk', label: '钉钉推送', desc: '通过钉钉Webhook推送', enabled: false, fields: [{ key: 'webhook', placeholder: 'Webhook URL', value: '' }] },
])

async function handleUpdateProfile() {
  try {
    await authApi.updateProfile(profileForm)
    await authStore.fetchUser()
    ElMessage.success('保存成功')
  } catch { /* handled */ }
}

async function handleChangePassword() {
  const valid = await pwdFormRef.value?.validate().catch(() => false)
  if (!valid) return
  try {
    await authApi.changePassword({ old_password: pwdForm.old_password, new_password: pwdForm.new_password })
    ElMessage.success('密码修改成功')
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdForm.confirm_password = ''
  } catch { /* handled */ }
}

async function handlePushChange(channel: any) {
  try {
    const config: Record<string, any> = { channel: channel.key, enabled: channel.enabled }
    if (channel.fields) {
      for (const field of channel.fields) {
        config[field.key] = field.value
      }
    }
    await signalApi.updatePushConfig({ channel: channel.key, enabled: channel.enabled, config })
    ElMessage.success('推送配置已保存')
  } catch { /* handled */ }
}

async function handleSavePushConfigs() {
  for (const channel of pushChannels) {
    await handlePushChange(channel)
  }
}

function handleSaveCollectConfig() {
  ElMessage.success('采集配置已保存（前端本地）')
}

function handleThemeChange(mode: string) {
  themeStore.setTheme(mode as any)
}

async function handleRiseFallChange(mode: string) {
  themeStore.setRiseFallMode(mode as any)
  try {
    await authApi.updateProfile({ rise_fall_mode: mode })
    await authStore.fetchUser()
  } catch { /* ignore */ }
}

onMounted(() => {
  profileForm.nickname = authStore.user?.nickname || ''
  profileForm.email = authStore.user?.email || ''
})
</script>

<style scoped>
.settings-page {
  padding: 0;
  max-width: 800px;
}

.push-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.push-item {
  padding: 16px;
  background: var(--color-fill);
  border-radius: var(--border-radius);
}

.push-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.push-label {
  font-weight: 500;
}

.push-desc {
  font-size: 12px;
  color: var(--color-text-tertiary);
}

.push-config {
  margin-top: 8px;
}

.about-section {
  padding: 20px 0;
}

.about-section h3 {
  margin-bottom: 16px;
}

.about-section p {
  margin-bottom: 8px;
  color: var(--color-text-secondary);
}
</style>
