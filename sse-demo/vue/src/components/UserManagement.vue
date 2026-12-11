<template>
  <div class="user-management">
     
    <BiddingPanel />
    <h2 class="page-title">用户信息管理</h2>
    <div class="action-bar">
      <el-button type="danger">批量删除</el-button>
      <div class="search-box">
        <el-input placeholder="搜索" style="width: 200px; margin-right: 10px;"></el-input>
        <el-button type="primary">搜索</el-button>
      </div>
    </div>
    <div class="table-container">
      <el-table :data="users" style="width: 100%">
        <el-table-column type="selection" width="55"></el-table-column>
        <el-table-column prop="name" label="姓名" width="120"></el-table-column>
        <el-table-column prop="username" label="用户名" width="120"></el-table-column>
        <el-table-column prop="password" label="密码" width="120"></el-table-column>
        <el-table-column prop="email" label="邮箱" width="200"></el-table-column>
        <el-table-column prop="registerTime" label="注册时间"></el-table-column>
        <el-table-column label="操作" width="150">
          <template slot-scope="scope">
            <el-button type="primary" size="small" style="margin-right: 10px;">编辑</el-button>
            <el-button type="danger" size="small">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
    <div class="pagination">
      <el-pagination
        layout="prev, pager, next"
        :total="4"
        :current-page="1"
        :page-size="10"
        @current-change="handleCurrentChange"
      ></el-pagination>
    </div>
  </div>
</template>

<script>
import BiddingPanel from './BiddingPanel.vue';
export default {
  name: 'UserManagement',
  components: { BiddingPanel },
  data() {
    return {
      users: [
        {
          id: 1,
          name: '张三',
          username: '用户1',
          password: '密码1',
          email: 'user1@example.com',
          registerTime: '2024-01-05 17:02:32'
        },
        {
          id: 2,
          name: '李四',
          username: '用户2',
          password: '密码2',
          email: 'user2@example.com',
          registerTime: '2024-01-05 17:02:32'
        },
        {
          id: 3,
          name: '去玩儿',
          username: '用户1',
          password: '密码1',
          email: '139525710@qq.com',
          registerTime: '2024-01-10 04:25:22'
        },
        {
          id: 4,
          name: '一个',
          username: '管理员',
          password: '管理',
          email: '139525710@qq.com',
          registerTime: '2024-01-10 21:16:43'
        }
      ]
    }
  },
  methods: {
    handleCurrentChange(val) {
      console.log(`当前页: ${val}`);
    }
  }
}
</script>

<style scoped>
.user-management {
  flex: 1;
  padding: 20px;
  margin-left: 200px;
  min-height: 100vh;
  background-color: #f5f5f5;
}

.page-title {
  font-size: 24px;
  font-weight: bold;
  margin-bottom: 20px;
  text-align: center;
  color: #333;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding: 15px;
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.search-box {
  display: flex;
  align-items: center;
}

.table-container {
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  overflow: hidden;
  margin-bottom: 20px;
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  margin-top: 20px;
}
</style>