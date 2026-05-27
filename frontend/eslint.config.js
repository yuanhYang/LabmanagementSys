import js from '@eslint/js'
import pluginVue from 'eslint-plugin-vue'
import vueTsEslintConfig from '@vue/eslint-config-typescript'
import prettierConfig from 'eslint-config-prettier'

export default [
  // 忽略文件
  {
    ignores: [
      'dist/**',
      'node_modules/**',
      '*.d.ts',
      'coverage/**',
      '.vscode/**',
      '.git/**'
    ]
  },

  // 基础JavaScript配置
  js.configs.recommended,

  // Vue.js配置
  ...pluginVue.configs['flat/essential'],

  // TypeScript配置
  ...vueTsEslintConfig(),

  // Prettier配置（必须放在最后）
  prettierConfig,

  // 自定义规则
  {
    rules: {
      // Vue相关规则
      'vue/multi-word-component-names': 'off',
      'vue/no-unused-vars': 'error',
      'vue/no-multiple-template-root': 'off',
      
      // TypeScript相关规则
      '@typescript-eslint/no-unused-vars': ['error', { 
        argsIgnorePattern: '^_',
        varsIgnorePattern: '^_'
      }],
      '@typescript-eslint/no-explicit-any': 'warn',
      
      // 通用规则
      'no-console': 'off',
      'no-debugger': 'off',
      'prefer-const': 'error',
      'no-var': 'error'
    }
  },

  // Vue文件特定配置
  {
    files: ['**/*.vue'],
    languageOptions: {
      parserOptions: {
        parser: '@typescript-eslint/parser',
        extraFileExtensions: ['.vue']
      }
    },
    rules: {
      'vue/component-tags-order': ['error', {
        order: ['template', 'script', 'style']
      }],
      'vue/component-name-in-template-casing': ['error', 'PascalCase'],
      'vue/define-macros-order': ['error', {
        order: ['defineOptions', 'defineProps', 'defineEmits', 'defineSlots']
      }]
    }
  }
]
