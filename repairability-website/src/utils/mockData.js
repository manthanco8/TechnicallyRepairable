// Deterministic mock electronics repair dataset generator for Demo Mode.

const CATEGORY_PROFILES = [
  {
    category: "Smartphone",
    weight: 26,
    brands: ["Apple", "Samsung", "Google", "Xiaomi", "OnePlus"],
    problems: [
      ["Battery Degradation", 30],
      ["Broken / Cracked Screen", 28],
      ["Charging Port Failure", 18],
      ["Water / Liquid Damage", 10],
      ["Audio / Speaker Distortion", 8],
      ["Software / Firmware Lock", 6],
    ],
    successProb: 0.56,
    partialProb: 0.16,
  },
  {
    category: "Laptop",
    weight: 24,
    brands: ["Dell", "Lenovo", "HP", "Apple", "Asus"],
    problems: [
      ["Battery Degradation", 24],
      ["Overheating / Thermal Throttling", 20],
      ["Keyboard / Trackpad Fault", 18],
      ["Charging Port Failure", 14],
      ["Broken / Cracked Screen", 12],
      ["Storage / SSD Failure", 12],
    ],
    successProb: 0.64,
    partialProb: 0.15,
  },
  {
    category: "Audio / Headphones",
    weight: 13,
    brands: ["Sony", "Bose", "Apple", "Sennheiser", "JBL"],
    problems: [
      ["Battery Degradation", 28],
      ["Solder Joint / Loose Connector", 26],
      ["Audio / Speaker Distortion", 22],
      ["Charging Port Failure", 14],
      ["Water / Liquid Damage", 10],
    ],
    successProb: 0.44,
    partialProb: 0.14,
  },
  {
    category: "Small Kitchen Appliance",
    weight: 12,
    brands: ["Philips", "Breville", "Bosch", "KitchenAid", "Cuisinart"],
    problems: [
      ["Power Supply / No Power", 30],
      ["Motor / Mechanical Jam", 28],
      ["Solder Joint / Loose Connector", 18],
      ["Overheating / Thermal Throttling", 14],
      ["Water / Liquid Damage", 10],
    ],
    successProb: 0.67,
    partialProb: 0.13,
  },
  {
    category: "Tablet",
    weight: 9,
    brands: ["Apple", "Samsung", "Lenovo", "Microsoft"],
    problems: [
      ["Broken / Cracked Screen", 34],
      ["Battery Degradation", 28],
      ["Charging Port Failure", 20],
      ["Software / Firmware Lock", 10],
      ["Audio / Speaker Distortion", 8],
    ],
    successProb: 0.48,
    partialProb: 0.16,
  },
  {
    category: "Gaming Console",
    weight: 7,
    brands: ["Sony", "Microsoft", "Nintendo"],
    problems: [
      ["Overheating / Thermal Throttling", 28],
      ["Charging Port Failure", 24],
      ["Storage / SSD Failure", 18],
      ["Power Supply / No Power", 16],
      ["Motor / Mechanical Jam", 14],
    ],
    successProb: 0.59,
    partialProb: 0.17,
  },
  {
    category: "Desktop PC",
    weight: 5,
    brands: ["Custom Build", "Dell", "HP", "Lenovo"],
    problems: [
      ["Power Supply / No Power", 28],
      ["Storage / SSD Failure", 24],
      ["Overheating / Thermal Throttling", 24],
      ["Software / Firmware Lock", 14],
      ["Solder Joint / Loose Connector", 10],
    ],
    successProb: 0.82,
    partialProb: 0.10,
  },
  {
    category: "Monitor / TV",
    weight: 4,
    brands: ["LG", "Samsung", "Dell", "Sony"],
    problems: [
      ["Power Supply / No Power", 38],
      ["Broken / Cracked Screen", 28],
      ["Solder Joint / Loose Connector", 20],
      ["Overheating / Thermal Throttling", 14],
    ],
    successProb: 0.45,
    partialProb: 0.12,
  },
];

const BARRIERS_BY_STATUS = {
  Failed: [
    ["Spare Parts Unavailable", 28],
    ["Cost Exceeds Replacement", 24],
    ["Proprietary Screws / Glue", 18],
    ["Software / DRM Pairing Lock", 13],
    ["Discontinued Component", 10],
    ["Missing Repair Manual / Schematics", 7],
  ],
  Partial: [
    ["Spare Parts Unavailable", 29],
    ["Missing Repair Manual / Schematics", 24],
    ["Specialized Tools Required", 20],
    ["Cost Exceeds Replacement", 15],
    ["Proprietary Screws / Glue", 12],
  ],
  Succeeded: [
    ["No Barrier / Smooth Repair", 68],
    ["Proprietary Screws / Glue", 12],
    ["Missing Repair Manual / Schematics", 10],
    ["Specialized Tools Required", 6],
    ["Spare Parts Unavailable", 4],
  ],
};

function createRng(seed = 42) {
  let state = seed >>> 0;
  return () => {
    state = (1664525 * state + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function weightedPick(rng, items, weightFn) {
  const total = items.reduce((acc, item) => acc + weightFn(item), 0);
  let target = rng() * total;
  for (const item of items) {
    target -= weightFn(item);
    if (target <= 0) return item;
  }
  return items[items.length - 1];
}

export function getMockRepairData(numRecords = 360, seed = 42) {
  const rng = createRng(seed);
  const startMs = Date.UTC(2021, 0, 10);
  const endMs = Date.UTC(2025, 10, 15);
  const spanDays = Math.floor((endMs - startMs) / 86400000);

  const rows = [];
  for (let i = 1; i <= numRecords; i += 1) {
    const profile = weightedPick(rng, CATEGORY_PROFILES, (p) => p.weight);
    const brand = profile.brands[Math.floor(rng() * profile.brands.length)];
    const problem = weightedPick(rng, profile.problems, (p) => p[1])[0];

    const dayOffset = Math.floor(rng() * spanDays);
    const dt = new Date(startMs + dayOffset * 86400000);
    const isoDate = dt.toISOString().slice(0, 10);
    const year = dt.getUTCFullYear();

    const yearBonus = Math.max(0, year - 2021) * 0.015;
    const roll = rng();
    const successCutoff = Math.min(0.92, profile.successProb + yearBonus);
    const partialCutoff = Math.min(0.98, successCutoff + profile.partialProb);

    let status = "Failed";
    if (roll < successCutoff) status = "Succeeded";
    else if (roll < partialCutoff) status = "Partial";

    let barrier = weightedPick(rng, BARRIERS_BY_STATUS[status], (b) => b[1])[0];
    if ((profile.category === "Smartphone" || profile.category === "Tablet") && status !== "Succeeded" && rng() < 0.25) {
      barrier = rng() < 0.5 ? "Proprietary Screws / Glue" : "Software / DRM Pairing Lock";
    }

    const estCost = Number((status !== "Failed" ? 12 + rng() * 133 : 45 + rng() * 215).toFixed(2));

    rows.push({
      repair_id: `REP-${String(i).padStart(4, "0")}`,
      repair_date: isoDate,
      year,
      device_category: profile.category,
      brand,
      problem,
      repair_status: status,
      repair_barrier: barrier,
      estimated_cost_usd: estCost,
    });
  }

  rows.sort((a, b) => a.repair_date.localeCompare(b.repair_date));
  return rows;
}
