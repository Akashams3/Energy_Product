import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Link2, Plus, Loader2, CheckCircle2, AlertTriangle, Trash2, Save, Package, Snowflake, Wind, Monitor, Plug, Lightbulb, Tv, CookingPot, Shirt, Droplets, X } from 'lucide-react';
import clsx from 'clsx';

const API_BASE = 'http://localhost:8000/api';

const CATEGORIES = [
  'AC', 'Fan', 'Fridge', 'Washing Machine', 'TV', 'Microwave',
  'Water Heater', 'Iron', 'Water Purifier', 'Laptop', 'Desktop',
  'Monitor', 'LED Light', 'CFL Light', 'Mixer/Grinder', 'Induction Cooktop',
  'Air Fryer', 'Vacuum Cleaner', 'Hair Dryer', 'Toaster', 'Coffee Maker',
  'Rice Cooker', 'Router', 'CCTV Camera', 'Set-top Box', 'Juicer',
  'Inverter/UPS', 'Printer', 'Other'
];

const ROOMS = [
  'Hall', 'Bedroom', 'Kitchen', 'Bathroom', 'Balcony',
  'Study Room', 'Dining Room', 'Guest Room', 'Kids Room', 'Garage', 'Other'
];

const getCategoryIcon = (category) => {
  const cat = (category || '').toLowerCase();
  if (cat.includes('ac') || cat.includes('air conditioner')) return <Snowflake className="w-4 h-4" />;
  if (cat.includes('fan')) return <Wind className="w-4 h-4" />;
  if (cat.includes('tv') || cat.includes('monitor')) return <Tv className="w-4 h-4" />;
  if (cat.includes('light') || cat.includes('led') || cat.includes('cfl')) return <Lightbulb className="w-4 h-4" />;
  if (cat.includes('cook') || cat.includes('microwave') || cat.includes('rice') || cat.includes('toaster')) return <CookingPot className="w-4 h-4" />;
  if (cat.includes('wash') || cat.includes('iron') || cat.includes('shirt')) return <Shirt className="w-4 h-4" />;
  if (cat.includes('water') || cat.includes('purif')) return <Droplets className="w-4 h-4" />;
  if (cat.includes('laptop') || cat.includes('desktop') || cat.includes('monitor')) return <Monitor className="w-4 h-4" />;
  return <Plug className="w-4 h-4" />;
};

export default function AddAppliance({ onSaved }) {
  // Form state
  const [category, setCategory] = useState('');
  const [url, setUrl] = useState('');
  const [quantity, setQuantity] = useState(1);
  const [room, setRoom] = useState('Hall');

  // Local list (before saving to backend)
  const [localList, setLocalList] = useState([]);
  
  // Saved appliances from backend
  const [savedAppliances, setSavedAppliances] = useState([]);

  // UI State
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Load existing appliances on mount
  useEffect(() => {
    fetch(`${API_BASE}/appliances`)
      .then(res => res.ok ? res.json() : [])
      .then(data => setSavedAppliances(data))
      .catch(() => {});
  }, []);

  const addToList = () => {
    if (!category) {
      setError('Please select a category');
      return;
    }

    const item = {
      id: Date.now() + Math.random(), // temp local id
      category,
      url: url.trim() || null,
      quantity,
      room,
    };

    setLocalList(prev => [...prev, item]);
    // Reset form
    setCategory('');
    setUrl('');
    setQuantity(1);
    setRoom('Hall');
    setError('');
  };

  const removeFromList = (id) => {
    setLocalList(prev => prev.filter(item => item.id !== id));
  };

  const removeFromSaved = async (id) => {
    try {
      await fetch(`${API_BASE}/appliances/${id}`, { method: 'DELETE' });
      setSavedAppliances(prev => prev.filter(a => a.id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  const saveAll = async () => {
    if (localList.length === 0) {
      setError('Add at least one appliance to the list first');
      return;
    }

    setSaving(true);
    setError('');
    setSuccessMsg('');

    try {
      const bulkPayload = {
        appliances: localList.map(item => ({
          url: item.url,
          category: item.category,
          room: item.room,
          quantity: item.quantity,
          name: item.category,
          power_watts: null,
        }))
      };

      const res = await fetch(`${API_BASE}/appliances/bulk`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(bulkPayload),
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Failed to save appliances');

      setSavedAppliances(prev => [...data, ...prev]);
      setLocalList([]);
      setSuccessMsg(`${data.length} appliance(s) saved successfully!`);
      if (onSaved) onSaved();
      
      setTimeout(() => setSuccessMsg(''), 4000);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* ── TITLE ──────────────────────────────────────── */}
      <div>
        <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
            <Package className="w-4 h-4 text-neon" />
          </div>
          ADD APPLIANCES
        </h2>
        <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
          Add your home appliances with their Amazon link. Our AI agent will extract energy profiles automatically.
        </p>
      </div>

      {/* ── ADD FORM ───────────────────────────────────── */}
      <div className="glass-card p-6 space-y-5" id="appliance-form">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          {/* Category */}
          <div>
            <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
              Category *
            </label>
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="w-full bg-black/40 border border-white/10 rounded-xl py-3 px-4 text-white focus:border-neon focus:ring-1 focus:ring-neon font-outfit text-sm appearance-none cursor-pointer"
              id="select-category"
            >
              <option value="">Select appliance type...</option>
              {CATEGORIES.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          {/* Room */}
          <div>
            <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
              Room / Location
            </label>
            <select
              value={room}
              onChange={(e) => setRoom(e.target.value)}
              className="w-full bg-black/40 border border-white/10 rounded-xl py-3 px-4 text-white focus:border-neon focus:ring-1 focus:ring-neon font-outfit text-sm appearance-none cursor-pointer"
              id="select-room"
            >
              {ROOMS.map(r => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
        </div>

        {/* Amazon URL */}
        <div>
          <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
            Amazon Link <span className="text-white/20">(optional — improves accuracy)</span>
          </label>
          <div className="relative group">
            <div className="absolute inset-y-0 left-0 flex items-center pl-4 pointer-events-none text-white/30 group-focus-within:text-neon transition-colors">
              <Link2 className="w-4 h-4" />
            </div>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://amazon.in/dp/..."
              className="w-full bg-black/40 border border-white/10 rounded-xl py-3 pl-10 pr-4 text-white placeholder:text-white/20 focus:outline-none focus:border-neon focus:ring-1 focus:ring-neon font-mono text-sm transition-all"
              id="input-amazon-url"
            />
          </div>
        </div>

        {/* Quantity + Add Button */}
        <div className="flex items-end gap-4">
          <div className="w-32">
            <label className="text-xs font-mono text-textMuted uppercase mb-2 block tracking-wider">
              Quantity
            </label>
            <input
              type="number"
              min="1"
              max="20"
              value={quantity}
              onChange={(e) => setQuantity(Math.max(1, parseInt(e.target.value) || 1))}
              onFocus={(e) => e.target.select()}
              className="w-full bg-black/40 border border-white/10 rounded-xl py-3 px-4 text-white text-center focus:border-neon focus:ring-1 focus:ring-neon font-mono text-lg"
              id="input-quantity"
            />
          </div>

          <button
            onClick={addToList}
            disabled={!category}
            className="btn-primary flex items-center gap-2 flex-1 justify-center disabled:opacity-30"
            id="btn-add-to-list"
          >
            <Plus className="w-5 h-5" />
            ADD TO LIST
          </button>
        </div>
      </div>

      {/* ── ERROR ──────────────────────────────────────── */}
      <AnimatePresence>
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex items-center gap-3 p-3 bg-red-500/10 border border-red-500/20 rounded-xl text-red-400 text-sm font-mono"
          >
            <AlertTriangle className="w-4 h-4 shrink-0" />
            {error}
            <button onClick={() => setError('')} className="ml-auto"><X className="w-4 h-4" /></button>
          </motion.div>
        )}
        {successMsg && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="flex items-center gap-3 p-3 bg-neon/10 border border-neon/20 rounded-xl text-neon text-sm font-mono"
          >
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            {successMsg}
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── LOCAL LIST (Unsaved) ────────────────────────── */}
      {localList.length > 0 && (
        <div className="glass-card p-6" id="unsaved-list">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-syne font-bold text-lg text-white">
              PENDING ({localList.length})
              <span className="text-xs font-mono text-yellow-400/70 ml-2">unsaved</span>
            </h3>
            <button
              onClick={saveAll}
              disabled={saving}
              className="btn-primary flex items-center gap-2 text-sm py-2"
              id="btn-save-all"
            >
              {saving ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <Save className="w-4 h-4" />
              )}
              {saving ? 'SCRAPING & SAVING...' : 'SAVE ALL'}
            </button>
          </div>

          <div className="space-y-3">
            {localList.map((item, i) => (
              <motion.div
                key={item.id}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.05 }}
                className="appliance-row"
              >
                <div className="w-9 h-9 rounded-lg bg-yellow-400/10 flex items-center justify-center text-yellow-400">
                  {getCategoryIcon(item.category)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-outfit font-medium text-white text-sm">{item.category}</div>
                  <div className="font-mono text-xs text-textMuted flex items-center gap-2 mt-0.5">
                    <span>{item.room}</span>
                    <span className="text-white/20">•</span>
                    <span>x{item.quantity}</span>
                    {item.url && (
                      <>
                        <span className="text-white/20">•</span>
                        <span className="text-neonBlue truncate max-w-[200px]">🔗 Link attached</span>
                      </>
                    )}
                  </div>
                </div>
                <button
                  onClick={() => removeFromList(item.id)}
                  className="p-2 hover:bg-red-500/10 rounded-lg text-white/30 hover:text-red-400 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* ── SAVED APPLIANCES ───────────────────────────── */}
      {savedAppliances.length > 0 && (
        <div className="glass-card p-6" id="saved-list">
          <h3 className="font-syne font-bold text-lg text-white mb-4 flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-neon" />
            SAVED DEVICES ({savedAppliances.length})
          </h3>

          <div className="space-y-2">
            {savedAppliances.map((app, i) => (
              <motion.div
                key={app.id}
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ delay: i * 0.03 }}
                className="appliance-row"
              >
                <div className="w-9 h-9 rounded-lg bg-neon/10 flex items-center justify-center text-neon">
                  {getCategoryIcon(app.category)}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="font-outfit font-medium text-white text-sm truncate">{app.name}</div>
                  <div className="font-mono text-xs text-textMuted flex items-center gap-2 mt-0.5 flex-wrap">
                    <span>{app.room}</span>
                    <span className="text-white/20">•</span>
                    <span>x{app.quantity}</span>
                    <span className="text-white/20">•</span>
                    <span className="text-neon">{app.power_watts}W</span>
                    <span className="text-white/20">•</span>
                    <span className={clsx(
                      'px-1.5 py-0.5 rounded text-[10px] uppercase border',
                      app.source === 'scraped' ? 'text-neon border-neon/20 bg-neon/5' :
                      app.source === 'llm_extracted' ? 'text-neonBlue border-neonBlue/20 bg-neonBlue/5' :
                      'text-yellow-400 border-yellow-400/20 bg-yellow-400/5'
                    )}>
                      {app.source}
                    </span>
                    {app.confidence < 0.7 && (
                      <span className="text-yellow-400 text-[10px]">⚠ low confidence</span>
                    )}
                  </div>
                </div>
                <button
                  onClick={() => removeFromSaved(app.id)}
                  className="p-2 hover:bg-red-500/10 rounded-lg text-white/30 hover:text-red-400 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* Empty state */}
      {localList.length === 0 && savedAppliances.length === 0 && (
        <div className="text-center py-12 glass-card border-dashed">
          <Package className="w-12 h-12 text-white/10 mx-auto mb-4" />
          <p className="text-textMuted font-outfit">No appliances added yet.</p>
          <p className="text-white/30 text-sm font-mono mt-1">Select a category above and click "Add to List"</p>
        </div>
      )}
    </div>
  );
}
