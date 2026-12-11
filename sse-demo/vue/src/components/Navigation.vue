<template>
  <div class="navigation">
    <div class="logo">
      <img src="https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image?prompt=cute%20cartoon%20dog%20logo%20for%20pet%20boarding%20system&image_size=square" alt="宠物寄养" class="logo-img">
      <h1>宠物寄养</h1>
      <p>后台管理系统</p>
    </div>
    <el-menu
      default-active="3"
      class="el-menu-vertical-demo"
      @select="handleSelect"
    >
      <el-menu-item index="1">
        <i class="el-icon-s-home"></i>
        <span slot="title">首页</span>
      </el-menu-item>
      <!-- <el-menu-item index="2">
        <i class="el-icon-document"></i>
        <span slot="title">第一个sse</span>
      </el-menu-item> -->
      <el-menu-item index="3">
        <i class="el-icon-user"></i>
        <span slot="title">用户信息</span>
      </el-menu-item>
      <el-menu-item index="4">
        <i class="el-icon-notebook-2"></i>
        <span slot="title">申请信息</span>
      </el-menu-item>
      <el-menu-item index="5">
        <i class="el-icon-home"></i>
        <span slot="title">管理</span>
      </el-menu-item>
      <el-menu-item index="6">
        <i class="el-icon-back"></i>
        <span slot="title">sse</span>
      </el-menu-item>
    </el-menu>
  </div>
</template>

<script>
export default {
  name: 'Navigation',
  methods: {
    handleSelect(key, keyPath) {
      console.log(key, keyPath);
      this.$emit('select-menu', key);
    }
  }
}
</script>

<style scoped>
.navigation {
  width: 200px;
  height: 100vh;
  background-color: #f8f9fa;
  border-right: 1px solid #e9ecef;
  padding: 20px 0;
  position: fixed;
  left: 0;
  top: 0;
  overflow-y: auto;
}

.logo {
  text-align: center;
  margin-bottom: 30px;
  padding: 0 20px;
}

.logo-img {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  margin-bottom: 10px;
}

.logo h1 {
  font-size: 18px;
  font-weight: bold;
  margin: 0 0 5px 0;
  color: #333;
}

.logo p {
  font-size: 12px;
  color: #666;
  margin: 0;
}

.el-menu-vertical-demo {
  width: 100%;
}

.el-menu {
  border-right: none;
}
</style>