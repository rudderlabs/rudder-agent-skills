# Terraform provider

The provider `rudderlabs/rudderstack` for Terraform.

## A problem to report

- `terraform plan` or `terraform apply` fails inside the provider with HCL that matches the provider's docs.
- The provider shows a change on each plan for a resource that nobody changed.
- The provider has no resource, data source or field for what the user needs.
- The provider's docs name an argument or a value that the provider refuses.

## Not a problem to report

- An HCL syntax error, a wrong reference or a missing variable in the user's own files.
- A missing or wrong access token.
- A failure of Terraform itself, of a backend or of another provider.

## Evidence

- Version: `terraform version` prints Terraform and each provider. First line: `Terraform provider rudderstack <version>: ...`.
- `Tried:` `terraform plan` or `terraform apply`, and the resource type, such as `rudderstack_destination_...`. No resource name.
- `Result:` the kind of the error, such as `provider returned 400 on create`.
- `Where:` add `Terraform <version>`.
- With `submit_feedback`: leave `tool_name` out.

## Public issues

`https://github.com/rudderlabs/terraform-provider-rudderstack/issues/new/choose`
