# Real-World Design-First Instrumentation Examples

These examples demonstrate the full design-first workflow applied to RudderStack features.

## Example 1: RudderStack Audiences Feature

### Phase 1: Requirements

```markdown
## Feature: Audiences (Data Graph)

### Business Questions
- How many customers are creating audiences?
- What's the completion rate of audience creation?
- Which condition types are most used?
- Where do users drop off in the audience builder?

### Success Metrics
- Primary: Audience creation completion rate
- Secondary: Average conditions per audience

### Funnel Stages
1. Entry: User opens Audiences section
2. Start: User begins creating an audience
3. Configure: User adds conditions
4. Complete: User saves the audience
```

### Phase 2: Event Design

```markdown
## Events for Audiences

### Event: Audiences Section Viewed
- **When:** User navigates to Audiences in the web app
- **Why track:** Measures feature discovery
- **Funnel position:** Entry

### Event: Audience Creation Started
- **When:** User clicks "Create Audience" or starts from template
- **Why track:** Measures intent
- **Funnel position:** Start

### Event: Audience Condition Added
- **When:** User adds a condition to the audience builder
- **Why track:** Measures engagement depth
- **Funnel position:** Configure

### Event: Audience Created
- **When:** User successfully saves the audience
- **Why track:** Measures completion
- **Funnel position:** Complete

### Event: Audience Creation Failed
- **When:** Save fails due to validation or API error
- **Why track:** Identifies friction
- **Funnel position:** Error
```

### Phase 4: Properties with Domain Types

The RudderStack codebase has existing types. Align properties with them:

```typescript
// Existing code types
enum ConditionGroupType {
  AND = 'and',
  OR = 'or',
  AUDIENCE = 'audience',  // Audience within audience
}

enum AudienceStatus {
  DRAFT = 'draft',
  ACTIVE = 'active',
  ARCHIVED = 'archived',
}
```

Properties should match these exact values:

```yaml
# Property using code's enum values
version: rudder/v1
kind: properties
metadata:
  name: condition-properties
spec:
  properties:
    - id: condition_group_type
      name: condition_group_type
      type: string
      description: Type of condition group in audience builder
      config:
        enum:
          - and       # Match code exactly
          - or
          - audience
```

### Phase 5: Complete YAML

The remaining properties, the category, the events and the tracking plan rules. Events carry no property rules. The plan lists them.

```yaml
# properties/audience-properties.yaml
version: rudder/v1
kind: properties
metadata:
  name: audience-properties
spec:
  properties:
    - id: audience_id
      name: audience_id
      type: string
    - id: audience_name
      name: audience_name
      type: string
    - id: condition_count
      name: condition_count
      type: integer
    - id: template_id
      name: template_id
      type: string
    - id: creation_method
      name: creation_method
      type: string
    - id: error_code
      name: error_code
      type: string
    - id: error_message
      name: error_message
      type: string
```

```yaml
# categories/categories.yaml
version: rudder/v1
kind: categories
metadata:
  name: categories
spec:
  categories:
    - id: audiences
      name: Audiences
```

```yaml
# events/audiences.yaml
version: rudder/v1
kind: events
metadata:
  name: audience-events
spec:
  events:
    - id: audience_created
      name: Audience Created
      event_type: track
      description: User successfully created a new audience
      category: "#category:audiences"
    - id: audience_creation_failed
      name: Audience Creation Failed
      event_type: track
      description: Audience creation failed due to error
      category: "#category:audiences"
```

```yaml
# tracking-plans/web-app.yaml
version: rudder/v1
kind: tracking-plan
metadata:
  name: web-app
spec:
  id: web_app
  display_name: Web App Tracking Plan
  rules:
    - id: audience_created_rule
      type: event_rule
      event: "#event:audience_created"
      properties:
        - property: "#property:audience_id"
          required: true
        - property: "#property:audience_name"
          required: true
        - property: "#property:condition_count"
          required: true
        - property: "#property:condition_group_type"
          required: true
        - property: "#property:template_id"
        - property: "#property:creation_method"
    - id: audience_creation_failed_rule
      type: event_rule
      event: "#event:audience_creation_failed"
      properties:
        - property: "#property:error_code"
          required: true
        - property: "#property:error_message"
          required: true
        - property: "#property:audience_name"
        - property: "#property:condition_count"
```

---

## Example 2: Transformations Feature

### Event Design for Transformations

```markdown
## Events for Transformations

### Event: Transformation Created
- **When:** User creates a new transformation
- **Why track:** Measures feature adoption
- **Properties needed:** transformation_id, language, template_type

### Event: Transformation Tested
- **When:** User runs test on transformation
- **Why track:** Measures iteration behavior
- **Properties needed:** transformation_id, test_result, execution_time_ms

### Event: Transformation Published
- **When:** User publishes transformation to production
- **Why track:** Measures completion of workflow
- **Properties needed:** transformation_id, version, connected_destination_count
```

### Aligning with Code Types

```typescript
// From the codebase
type TransformationLanguage = 'javascript' | 'python';

interface TransformationTestResult {
  success: boolean;
  output?: object;
  error?: string;
  executionTimeMs: number;
}
```

Properties should use these exact shapes:

```yaml
version: rudder/v1
kind: properties
metadata:
  name: transformation-properties
spec:
  properties:
    - id: transformation_language
      name: transformation_language
      type: string
      description: Programming language of the transformation
      config:
        enum:
          - javascript
          - python
    - id: test_result
      name: test_result
      type: string
      description: Result of transformation test
      config:
        enum:
          - success
          - failure
          - timeout
```
