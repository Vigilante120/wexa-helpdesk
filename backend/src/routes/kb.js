const express = require('express');
const Article = require('../models/Article');
const { auth } = require('../middleware/auth');

const router = express.Router();

// Get articles
router.get('/', auth, async (req, res) => {
  try {
    const { query = '', status } = req.query;
    const filter = {};

    if (status) filter.status = status;
    if (query) filter.$text = { $search: query };

    const articles = await Article.find(filter).sort({ updatedAt: -1 });
    res.json({ success: true, articles });
  } catch (error) {
    console.error('Error fetching articles:', error);
    res.status(500).json({ message: 'Failed to fetch articles' });
  }
});

// Create article (Admin only)
router.post('/', auth, async (req, res) => {
  try {
    if (req.user.role !== 'admin') {
      return res.status(403).json({ message: 'Admin access required' });
    }

    const { title, body, tags = [], status = 'draft' } = req.body;

    if (!title || !body) {
      return res.status(400).json({ message: 'Title and body required' });
    }

    const article = new Article({ title, body, tags, status });
    await article.save();

    res.status(201).json({ success: true, article });
  } catch (error) {
    console.error('Error creating article:', error);
    res.status(500).json({ message: 'Failed to create article' });
  }
});

// Update article
router.put('/:id', auth, async (req, res) => {
  try {
    if (req.user.role !== 'admin') {
      return res.status(403).json({ message: 'Admin access required' });
    }

    const { title, body, tags, status } = req.body;
    const updates = {};

    if (title) updates.title = title;
    if (body) updates.body = body;
    if (tags) updates.tags = tags;
    if (status) updates.status = status;
    updates.updatedAt = new Date();

    const article = await Article.findByIdAndUpdate(req.params.id, updates, { new: true });

    if (!article) {
      return res.status(404).json({ message: 'Article not found' });
    }

    res.json({ success: true, article });
  } catch (error) {
    console.error('Error updating article:', error);
    res.status(500).json({ message: 'Failed to update article' });
  }
});

// Delete article
router.delete('/:id', auth, async (req, res) => {
  try {
    if (req.user.role !== 'admin') {
      return res.status(403).json({ message: 'Admin access required' });
    }

    const article = await Article.findByIdAndDelete(req.params.id);

    if (!article) {
      return res.status(404).json({ message: 'Article not found' });
    }

    res.json({ success: true, message: 'Article deleted' });
  } catch (error) {
    console.error('Error deleting article:', error);
    res.status(500).json({ message: 'Failed to delete article' });
  }
});

module.exports = router;
