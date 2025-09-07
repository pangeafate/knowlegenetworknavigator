# Multi-Layer Visualization Logic for Knowledge Network Navigator

## Core Visualization Philosophy

The Knowledge Network Navigator uses a three-tier zoom system that progressively reveals detail as users explore. Each zoom level serves a specific cognitive purpose: orientation at the galaxy level, exploration at the constellation level, and comprehension at the molecular level. The visualization never loads all 400,000 messages at once but instead dynamically adjusts what's visible based on camera distance and user focus.

## Three-Level Zoom Architecture

### Level 1: Galaxy View (Camera Distance > 1000 units)

**Purpose**: Provide immediate understanding of the knowledge landscape without overwhelming detail.

**What's Visible**:
- Only 5 to 8 main topic clusters displayed as large glowing spheres
- Topics are positioned using force-directed layout with semantic similarity determining attraction
- Node size represents total activity within that topic cluster (logarithmic scale)
- Node color indicates temporal heat: bright orange for recent activity, deep blue for older discussions
- Thick edges between topics show strong co-occurrence (many messages discussing both topics)
- No individual people or messages visible at this level

**Data Loading Strategy**:
- Pre-calculated topic positions stored in Neo4j as node properties
- Load only aggregated statistics, not individual messages
- Maximum 15 nodes and 30 edges rendered
- Each topic node contains collapsed data for potentially thousands of messages

**Visual Treatment**:
- Topics rendered as icosahedrons with pulsing glow effect
- Particle streams between topics show active information flow
- Gentle rotation when idle to show three-dimensional structure
- Labels always visible for main topics

### Level 2: Constellation View (Camera Distance 500-1000 units)

**Purpose**: Explore the relationship between people and topics, understanding who contributes where.

**What's Visible**:
- The focused topic cluster expands to show 20-40 subtopics
- Top 20 contributors appear as smaller spheres orbiting topics
- People positioned based on their contribution gravity to different topics
- Edge thickness represents contribution strength
- Ghost projections of people who contribute to multiple visible topics
- Thread bundles visible as curved paths between related discussions

**Data Loading Strategy**:
- Load when camera distance crosses 1000-unit threshold
- Query Neo4j for subtopics related to focused main topic
- Retrieve top contributors with more than 10 messages
- Maximum 100 nodes and 200 edges rendered
- Progressive loading: closest nodes load first

**Visual Treatment**:
- Subtopics as smaller icosahedrons
- People as spheres with size based on expertise score
- Orbital animation for people around their primary topic
- Semi-transparent edges to reduce visual clutter
- Labels appear on hover

### Level 3: Molecular View (Camera Distance < 500 units)

**Purpose**: Read actual content and understand specific conversations.

**What's Visible**:
- Individual messages as small nodes
- Complete thread structures with reply chains
- Reactions displayed as small particle effects
- Full text content available on click
- Timeline visible showing message sequence
- All participants in the focused thread

**Data Loading Strategy**:
- Triggered when zooming into specific thread or person
- Load maximum 1000 messages at once
- Stream additional messages on demand
- Use viewport culling to hide off-screen nodes
- Cache recently viewed threads

**Visual Treatment**:
- Messages as small spheres or text cards
- Reply chains shown as connected paths
- Temporal spacing on Z-axis
- Full opacity for relevant messages
- Detailed labels and metadata visible

## Dynamic Level-of-Detail (LOD) System

### Node Complexity Adjustment

**Far Distance (>2000 units)**:
- Render as simple points
- No textures or complex geometry
- Single color per node type
- No labels

**Medium Distance (500-2000 units)**:
- Basic geometric shapes (spheres, icosahedrons)
- Simple shading and glow effects
- Topic labels only
- Reduced particle effects

**Close Distance (<500 units)**:
- Complex geometry with multiple faces
- Textures and detailed materials
- Full labels with metadata
- All particle effects active
- Individual reaction emojis visible

### Edge Rendering Strategy

**Visibility Rules**:
- Show only edges between visible nodes
- Hide edges below weight threshold based on zoom level
- Bundle parallel edges going to same destination
- Use curved paths to reduce overlap
- Animate particles only on primary edges

**Performance Optimization**:
- Maximum 1000 edges rendered simultaneously
- Edges fade out before nodes when zooming out
- Use instanced rendering for similar edges
- Update edge visibility every 100ms during navigation

## View Switching Logic

### Topic-Centric to People-Centric Transition

**Animation Sequence** (2000ms total):
1. **Phase 1 (0-500ms)**: Fade out secondary elements
    - Reduce edge opacity to 20%
    - Dim topic labels
    - Stop particle animations

2. **Phase 2 (500-1500ms)**: Morph primary nodes
    - Topics shrink from size 30 to size 8
    - People grow from size 5 to size 20
    - Positions interpolate to new layout
    - Color transitions apply

3. **Phase 3 (1500-2000ms)**: Reveal new connections
    - Person-to-person edges fade in
    - New labels appear
    - Particle effects restart
    - Topic clouds materialize between people

**State Management**:
- Maintain both layouts in memory
- Interpolate between pre-calculated positions
- Preserve camera location and orientation
- Remember previous view state for quick switching

## Progressive Loading Strategy

### Initial Page Load

**Immediate Display** (0-3 seconds):
- Load 5-8 pre-calculated main topics
- Display with basic force simulation
- Show loading indicator for details
- Enable basic navigation

**Background Loading** (3-10 seconds):
- Fetch top 100 contributors
- Load recent activity data
- Pre-calculate common queries
- Cache frequent navigation paths

### On-Demand Loading Triggers

**Zoom Triggers**:
- Crossing 1000-unit threshold: Load constellation data
- Crossing 500-unit threshold: Load molecular data
- Focusing on node: Load related subgraph

**Search Triggers**:
- Query submission: Load relevant subgraph
- Filter change: Update visible nodes
- Time slider movement: Load temporal slice

### Memory Management

**Node Lifecycle**:
- Create when entering viewport or relevance threshold
- Hide when distance > visibility range
- Destroy when unused for 60 seconds
- Maximum 5000 nodes in memory

**Cache Strategy**:
- Keep galaxy view always loaded
- Cache last 3 visited constellations
- Store recent search results
- Preserve user's navigation history

## Interaction Response Patterns

### Click Interactions

**Single Click**:
- Select node and show info panel
- Highlight connected nodes
- Center camera smoothly over 1 second
- Load additional details if needed

**Double Click**:
- Zoom into node's constellation
- Trigger next zoom level loading
- Expand collapsed clusters
- Enter thread reading mode

### Hover Behaviors

**Node Hover**:
- Show preview card after 500ms
- Highlight all connections
- Display key statistics
- Preview child nodes if clustered

**Edge Hover**:
- Show relationship details
- Highlight connected nodes
- Display message count
- Show temporal activity

### Search Result Visualization

**Result Highlighting**:
- Relevant nodes glow with intensity based on score
- Non-relevant nodes fade to 20% opacity
- Connection paths illuminate
- Camera auto-centers on result cluster

**Focus Slider Behavior**:
- 100% confidence: Show only exact matches
- 75% confidence: Include strongly related nodes
- 50% confidence: Show peripherally related nodes
- 25% confidence: Display potential connections as ghosts
- 0% confidence: Show everything with relevance gradient

## Performance Boundaries

### Hard Limits

**Maximum Simultaneous Nodes**:
- Galaxy view: 15 nodes
- Constellation view: 100 nodes
- Molecular view: 1000 nodes
- Search results: 500 nodes

**Frame Rate Targets**:
- Must maintain 60 FPS with maximum nodes
- Degrade quality before dropping frames
- Disable animations if FPS < 30
- Show static view if FPS < 15

### Adaptive Quality

**Auto-Adjustment Rules**:
- If FPS < 45: Reduce particle count by 50%
- If FPS < 30: Disable glow effects
- If FPS < 20: Switch to simple geometries
- If node count > limit: Activate clustering

**User Controls**:
- Quality preset selector (Low/Medium/High/Ultra)
- Particle density slider
- Animation speed control
- Force simulation iterations limit

## Data-Driven Visual Encoding

### Size Mappings

**Node Sizes**:
- Topics: logarithm of message count × 10
- People: square root of expertise score × 5
- Messages: constant size 2
- Threads: number of messages / 10

### Color Schemes

**Temporal Coloring**:
- Last 24 hours: Bright red-orange
- Last week: Yellow
- Last month: Green
- Last 3 months: Cyan
- Older: Deep blue

**Sentiment Coloring**:
- Positive: Green spectrum
- Neutral: Gray-blue
- Negative: Red spectrum
- Mixed: Purple

**Activity Coloring**:
- High activity: Bright, saturated
- Medium activity: Normal saturation
- Low activity: Desaturated
- Inactive: Nearly grayscale

### Visual Hierarchy

**Primary Elements** (Always visible):
- Main topic clusters
- Key contributors
- Active discussions
- Search results

**Secondary Elements** (Visible on zoom):
- Subtopics
- Regular contributors
- Standard threads
- Historical data

**Tertiary Elements** (On demand):
- Individual messages
- Reactions
- Metadata
- Timestamps

This visualization logic ensures users can navigate from a bird's-eye view of all community knowledge down to individual message details without ever feeling overwhelmed or losing context. The progressive disclosure and dynamic loading strategies maintain performance while providing rich, explorable data visualization.