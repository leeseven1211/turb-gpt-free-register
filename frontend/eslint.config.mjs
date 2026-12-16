import js from '@eslint/js';
import tseslint from 'typescript-eslint';
import pluginVue from 'eslint-plugin-vue';
import prettierConfig from 'eslint-config-prettier';
import globals from 'globals';

export default tseslint.config(
  {
    ignores: [
      'node_modules/**',
      'src/api/schema.d.ts',
      'src/api/*-schema.d.ts',
      'src/generated/**',
      'tests/support/config/schemaNavigation.fixture.json',
      'src/features/config/schemaNavigation.fixture.json',
      '../webui/static/**',
    ],
  },
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...pluginVue.configs['flat/recommended'],
  {
    files: ['**/*.vue'],
    rules: {
      'no-undef': 'off',
    },
    languageOptions: {
      parserOptions: {
        parser: tseslint.parser,
        extraFileExtensions: ['.vue'],
      },
    },
  },
  {
    languageOptions: {
      globals: {
        ...globals.browser,
        ...globals.es2022,
      },
    },
    rules: {
      'vue/multi-word-component-names': 'off',
      'vue/require-default-prop': 'off',
      'vue/first-attribute-linebreak': 'off',
      'vue/attributes-order': 'off',
      'vue/no-v-html': 'error',
      '@typescript-eslint/no-explicit-any': 'warn',
      '@typescript-eslint/ban-ts-comment': 'error',
      '@typescript-eslint/no-unused-vars': [
        'error',
        { argsIgnorePattern: '^_', varsIgnorePattern: '^_', caughtErrorsIgnorePattern: '^_' },
      ],
      'no-unused-vars': 'off',
    },
  },
  {
    files: ['src/**/*.{ts,vue}'],
    ignores: ['src/**/*.test.ts'],
    rules: {
      '@typescript-eslint/no-explicit-any': 'error',
      'no-restricted-globals': [
        'error',
        { name: 'confirm', message: '请使用 shared/dialogService 的 confirmDialog' },
        { name: 'prompt', message: '请使用 shared/dialogService 的 promptDialog' },
      ],
      'no-restricted-properties': [
        'error',
        { object: 'window', property: 'confirm', message: '请使用 shared/dialogService 的 confirmDialog' },
        { object: 'window', property: 'prompt', message: '请使用 shared/dialogService 的 promptDialog' },
        {
          object: 'globalThis',
          property: 'confirm',
          message: '请使用 shared/dialogService 的 confirmDialog',
        },
        {
          object: 'globalThis',
          property: 'prompt',
          message: '请使用 shared/dialogService 的 promptDialog',
        },
      ],
    },
  },
  {
    files: ['scripts/**/*.{js,mjs}', 'vite.config.ts', 'eslint.config.mjs'],
    languageOptions: {
      globals: {
        ...globals.node,
      },
    },
  },
  {
    files: ['**/*.test.ts', 'tests/**/*.ts'],
    rules: {
      'vue/one-component-per-file': 'off',
    },
    languageOptions: {
      globals: {
        ...globals.node,
        describe: 'readonly',
        it: 'readonly',
        test: 'readonly',
        expect: 'readonly',
        beforeEach: 'readonly',
        afterEach: 'readonly',
        beforeAll: 'readonly',
        afterAll: 'readonly',
        vi: 'readonly',
      },
    },
  },
  prettierConfig,
);
