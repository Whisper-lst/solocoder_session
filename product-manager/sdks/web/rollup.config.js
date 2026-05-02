import resolve from '@rollup/plugin-node-resolve';
import commonjs from '@rollup/plugin-commonjs';
import typescript from '@rollup/plugin-typescript';
import terser from '@rollup/plugin-terser';
import dts from 'rollup-plugin-dts';

const isProduction = process.env.NODE_ENV === 'production';

const plugins = [
  resolve(),
  commonjs(),
  typescript({ tsconfig: './tsconfig.json' }),
  isProduction && terser(),
].filter(Boolean);

const external = ['react', 'react-dom', 'vue'];

const outputConfig = {
  sourcemap: !isProduction,
  exports: 'named',
  preserveModules: false,
};

export default [
  {
    input: 'src/index.ts',
    output: [
      {
        file: 'dist/index.cjs.js',
        format: 'cjs',
        ...outputConfig,
      },
      {
        file: 'dist/index.esm.js',
        format: 'esm',
        ...outputConfig,
      },
    ],
    plugins,
    external,
  },
  {
    input: 'src/react/index.ts',
    output: [
      {
        file: 'dist/react.cjs.js',
        format: 'cjs',
        ...outputConfig,
      },
      {
        file: 'dist/react.esm.js',
        format: 'esm',
        ...outputConfig,
      },
    ],
    plugins,
    external,
  },
  {
    input: 'src/vue/index.ts',
    output: [
      {
        file: 'dist/vue.cjs.js',
        format: 'cjs',
        ...outputConfig,
      },
      {
        file: 'dist/vue.esm.js',
        format: 'esm',
        ...outputConfig,
      },
    ],
    plugins,
    external,
  },
  {
    input: 'src/index.ts',
    output: { file: 'dist/index.d.ts', format: 'esm' },
    plugins: [dts()],
  },
];
