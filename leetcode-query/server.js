import express from 'express';
import { LeetCodeCN } from './lib/index.js';

const app = express();
const port = 8000;

// 创建LeetCode中国站实例
const leetcodeCN = new LeetCodeCN();

app.use(express.json());

// 健康检查端点
app.get('/health', (req, res) => {
    res.json({ 
        status: 'ok', 
        timestamp: Date.now() / 1000 
    });
});

// 获取用户信息
app.get('/user/:username', async (req, res) => {
    try {
        const { username } = req.params;
        const user = await leetcodeCN.user(username);
        
        if (!user) {
            return res.status(404).json({ error: 'User not found' });
        }
        
        res.json(user);
    } catch (error) {
        console.error('Error fetching user:', error);
        res.status(500).json({ error: 'Failed to fetch user profile' });
    }
});

// 获取用户提交记录
app.get('/user/:username/submissions', async (req, res) => {
    try {
        const { username } = req.params;
        const limit = parseInt(req.query.limit) || 20;
        
        // 获取最近提交记录
        const submissions = await leetcodeCN.recent_submissions(username, limit);
        
        res.json(submissions);
    } catch (error) {
        console.error('Error fetching submissions:', error);
        res.status(500).json({ error: 'Failed to fetch submissions' });
    }
});

// 获取每日一题
app.get('/daily', async (req, res) => {
    try {
        const daily = await leetcodeCN.daily();
        res.json(daily);
    } catch (error) {
        console.error('Error fetching daily challenge:', error);
        res.status(500).json({ error: 'Failed to fetch daily challenge' });
    }
});

// 获取用户竞赛记录
app.get('/user/:username/contests', async (req, res) => {
    try {
        const { username } = req.params;
        // 注意：这个功能可能需要特定的实现
        const user = await leetcodeCN.user(username);
        
        if (!user) {
            return res.status(404).json({ error: 'User not found' });
        }
        
        // 返回竞赛相关信息（如果available）
        res.json({
            username: username,
            contests: user.contests || []
        });
    } catch (error) {
        console.error('Error fetching contests:', error);
        res.status(500).json({ error: 'Failed to fetch contest history' });
    }
});

app.listen(port, '0.0.0.0', () => {
    console.log(`LeetCode Query API server running at http://0.0.0.0:${port}`);
});