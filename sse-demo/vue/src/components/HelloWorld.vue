<template>
  <div class="hello">
    <h1>{{ msg }}</h1>
    <p>
      这是一个Vue 2项目的示例组件。
    </p>
    <h3>功能特性：</h3>
    <ul>
      <li>Vue 2.6.14</li>
      <li>Vue CLI 5</li>
      <li>ESLint 集成</li>
    </ul>
  </div>
</template>

<script>
export default {
  name: 'HelloWorld',
  props: {
    msg: {
      type: String,
      required: true
    }
  }
}
</script>

<style scoped>
.hello {
  margin: 20px;
  padding: 20px;
  border: 1px solid #eee;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

h1 {
  color: #42b983;
}

ul {
  text-align: left;
  max-width: 300px;
  margin: 20px auto;
}
</style>