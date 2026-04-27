import { motion } from 'framer-motion';
import { Sun, Zap, BatteryCharging, ChevronDown, AlertTriangle } from 'lucide-react';
import clsx from 'clsx';

const SOLAR_SEASON_OUTPUT = {
  summer: '100%',
  autumn: '75%',
  winter: '60%',
  monsoon: '40%',
};

export default function EnergySource({ energySources, setEnergySources }) {
  const toggle = (key) => {
    setEnergySources(prev => ({ ...prev, [key]: !prev[key] }));
  };

  const updateValue = (key, val) => {
    setEnergySources(prev => ({ ...prev, [key]: val }));
  };

  return (
    <div className="space-y-6">
      {/* ── TITLE ──────────────────────────────────────── */}
      <div>
        <h2 className="font-syne font-bold text-2xl text-white flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-neon/10 border border-neon/30 flex items-center justify-center">
            <Zap className="w-4 h-4 text-neon" />
          </div>
          ENERGY SOURCES
        </h2>
        <p className="text-sm text-textMuted font-outfit mt-2 ml-11">
          Select your available energy sources. This affects scheduling and cost calculations.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* ── SOLAR ─────────────────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0 }}
          onClick={() => toggle('solar_enabled')}
          className={clsx('toggle-card', energySources.solar_enabled ? 'active' : 'inactive')}
          id="toggle-solar"
        >
          <div className="absolute -top-6 -right-6 w-24 h-24 rounded-full bg-yellow-400/5 blur-2xl" />
          
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className={clsx(
                'w-12 h-12 rounded-xl flex items-center justify-center transition-colors',
                energySources.solar_enabled ? 'bg-yellow-400/20 text-yellow-400' : 'bg-white/5 text-white/30'
              )}>
                <Sun className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-syne font-bold text-white">SOLAR</h3>
                <p className="text-xs text-textMuted font-mono">Free energy</p>
              </div>
            </div>
            <div className={clsx(
              'w-12 h-7 rounded-full p-1 transition-colors cursor-pointer',
              energySources.solar_enabled ? 'bg-neon' : 'bg-white/10'
            )}>
              <div className={clsx(
                'w-5 h-5 rounded-full bg-white shadow-md transition-transform',
                energySources.solar_enabled ? 'translate-x-5' : 'translate-x-0'
              )} />
            </div>
          </div>

          {energySources.solar_enabled && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              className="space-y-3 pt-3 border-t border-white/10"
              onClick={(e) => e.stopPropagation()}
            >
              <div>
                <label className="text-xs font-mono text-textMuted uppercase block mb-1">
                  Panel Capacity (kW)
                </label>
                <input
                  type="number"
                  min="0.5"
                  step="0.5"
                  max="50"
                  value={energySources.solar_capacity_kw}
                  onChange={(e) => updateValue('solar_capacity_kw', parseFloat(e.target.value) || 0)}
                  className="w-full bg-black/40 border border-white/10 rounded-lg py-2 px-3 text-white font-mono text-sm focus:border-neon focus:ring-1 focus:ring-neon"
                  id="input-solar-capacity"
                />
              </div>
              <div className="text-xs font-mono text-yellow-400/70 bg-yellow-400/5 p-2 rounded-lg">
                ☀ Daily est: ~{(energySources.solar_capacity_kw * 5).toFixed(1)} kWh (peak season)
              </div>
            </motion.div>
          )}
        </motion.div>

        {/* ── EB (Electricity Board / Grid) ─────────────── */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          onClick={() => toggle('eb_enabled')}
          className={clsx('toggle-card', energySources.eb_enabled ? 'active' : 'inactive')}
          id="toggle-eb"
        >
          <div className="absolute -top-6 -right-6 w-24 h-24 rounded-full bg-neon/5 blur-2xl" />
          
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className={clsx(
                'w-12 h-12 rounded-xl flex items-center justify-center transition-colors',
                energySources.eb_enabled ? 'bg-neon/20 text-neon' : 'bg-white/5 text-white/30'
              )}>
                <Zap className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-syne font-bold text-white">EB</h3>
                <p className="text-xs text-textMuted font-mono">Grid power</p>
              </div>
            </div>
            <div className={clsx(
              'w-12 h-7 rounded-full p-1 transition-colors cursor-pointer',
              energySources.eb_enabled ? 'bg-neon' : 'bg-white/10'
            )}>
              <div className={clsx(
                'w-5 h-5 rounded-full bg-white shadow-md transition-transform',
                energySources.eb_enabled ? 'translate-x-5' : 'translate-x-0'
              )} />
            </div>
          </div>

          {energySources.eb_enabled && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              className="pt-3 border-t border-white/10"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="text-xs font-mono text-neon/70 bg-neon/5 p-2 rounded-lg">
                ⚡ 24/7 availability — billed per kWh as per your budget
              </div>
            </motion.div>
          )}
        </motion.div>

        {/* ── BATTERY ───────────────────────────────────── */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          onClick={() => toggle('battery_enabled')}
          className={clsx('toggle-card', energySources.battery_enabled ? 'active' : 'inactive')}
          id="toggle-battery"
        >
          <div className="absolute -top-6 -right-6 w-24 h-24 rounded-full bg-blue-400/5 blur-2xl" />
          
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className={clsx(
                'w-12 h-12 rounded-xl flex items-center justify-center transition-colors',
                energySources.battery_enabled ? 'bg-blue-400/20 text-blue-400' : 'bg-white/5 text-white/30'
              )}>
                <BatteryCharging className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-syne font-bold text-white">BATTERY</h3>
                <p className="text-xs text-textMuted font-mono">Stored energy</p>
              </div>
            </div>
            <div className={clsx(
              'w-12 h-7 rounded-full p-1 transition-colors cursor-pointer',
              energySources.battery_enabled ? 'bg-neon' : 'bg-white/10'
            )}>
              <div className={clsx(
                'w-5 h-5 rounded-full bg-white shadow-md transition-transform',
                energySources.battery_enabled ? 'translate-x-5' : 'translate-x-0'
              )} />
            </div>
          </div>

          {energySources.battery_enabled && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              className="space-y-3 pt-3 border-t border-white/10"
              onClick={(e) => e.stopPropagation()}
            >
              <div>
                <label className="text-xs font-mono text-textMuted uppercase block mb-1">
                  Battery Capacity (kWh)
                </label>
                <input
                  type="number"
                  min="1"
                  step="1"
                  max="100"
                  value={energySources.battery_capacity_kwh}
                  onChange={(e) => updateValue('battery_capacity_kwh', parseFloat(e.target.value) || 0)}
                  className="w-full bg-black/40 border border-white/10 rounded-lg py-2 px-3 text-white font-mono text-sm focus:border-neon focus:ring-1 focus:ring-neon"
                  id="input-battery-capacity"
                />
              </div>
              <div className="text-xs font-mono text-blue-400/70 bg-blue-400/5 p-2 rounded-lg">
                🔋 Stores excess solar for evening/night use
              </div>
            </motion.div>
          )}
        </motion.div>
      </div>

      {/* ── POWER CUT TOGGLE ──────────────────────────── */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
        onClick={() => toggle('power_cut')}
        className={clsx(
          'toggle-card cursor-pointer',
          energySources.power_cut ? 'border-red-500/30 bg-red-500/5' : 'border-white/5'
        )}
        id="toggle-power-cut"
      >
        <div className="absolute -top-6 -right-6 w-24 h-24 rounded-full bg-red-500/5 blur-2xl" />
        
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={clsx(
              'w-12 h-12 rounded-xl flex items-center justify-center transition-colors',
              energySources.power_cut ? 'bg-red-500/20 text-red-500' : 'bg-white/5 text-white/30'
            )}>
              <AlertTriangle className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-syne font-bold text-white flex items-center gap-2">
                POWER CUT MODE
                {energySources.power_cut && (
                  <span className="text-[10px] font-mono bg-red-500/20 text-red-400 px-2 py-0.5 rounded">ACTIVE</span>
                )}
              </h3>
              <p className="text-xs text-textMuted font-mono">EB unavailable, battery can't recharge</p>
            </div>
          </div>
          <div className={clsx(
            'w-12 h-7 rounded-full p-1 transition-colors cursor-pointer',
            energySources.power_cut ? 'bg-red-500' : 'bg-white/10'
          )}>
            <div className={clsx(
              'w-5 h-5 rounded-full bg-white shadow-md transition-transform',
              energySources.power_cut ? 'translate-x-5' : 'translate-x-0'
            )} />
          </div>
        </div>

        {energySources.power_cut && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            className="pt-3 mt-3 border-t border-red-500/20"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="text-xs font-mono text-red-400/90 bg-red-500/10 p-3 rounded-lg space-y-1">
              <div>⚠ EB (grid) is completely unavailable</div>
              <div>⚠ Battery cannot recharge (no EB to charge from)</div>
              <div>⚠ Only solar energy available during daylight (6 AM - 6 PM)</div>
              <div className="mt-2 pt-2 border-t border-red-500/20 text-red-300">
                Schedule will be drastically reduced to essential appliances only.
              </div>
            </div>
          </motion.div>
        )}
      </motion.div>

      {/* ── SUMMARY ────────────────────────────────────── */}
      <div className="glass-card p-5">
        <h4 className="font-syne font-bold text-sm uppercase text-white/60 mb-3">Energy Source Summary</h4>
        <div className="flex gap-4 flex-wrap">
          {energySources.solar_enabled && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-yellow-400/10 border border-yellow-400/20 rounded-lg">
              <Sun className="w-4 h-4 text-yellow-400" />
              <span className="text-xs font-mono text-yellow-400">Solar {energySources.solar_capacity_kw}kW</span>
            </div>
          )}
          {energySources.eb_enabled && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-neon/10 border border-neon/20 rounded-lg">
              <Zap className="w-4 h-4 text-neon" />
              <span className="text-xs font-mono text-neon">EB Grid</span>
            </div>
          )}
          {energySources.battery_enabled && (
            <div className="flex items-center gap-2 px-3 py-1.5 bg-blue-400/10 border border-blue-400/20 rounded-lg">
              <BatteryCharging className="w-4 h-4 text-blue-400" />
              <span className="text-xs font-mono text-blue-400">Battery {energySources.battery_capacity_kwh}kWh</span>
            </div>
          )}
          {!energySources.solar_enabled && !energySources.eb_enabled && !energySources.battery_enabled && (
            <div className="text-xs font-mono text-red-400">⚠ No energy source selected!</div>
          )}
        </div>
      </div>
    </div>
  );
}
