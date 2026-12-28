from .kinematics import compute_kinematic_metrics


DISSIPATION_FIELDS = (
    "dissipation_density_w_m3",
    "dissipation_support_mask",
    "dissipation_support_fraction",
    "dissipation_direct_fraction",
    "dissipation_power_mw",
    "dissipation_cycle_energy_mj",
)


def compute_viscous_dissipation(mask4d, flow, spacing, *, viscosity=4.0, rr=1000.0, spatial_gradient=None, dissipation_options=None):
    _, result = compute_kinematic_metrics(
        mask4d, flow, spacing, dissipation=True, viscosity=viscosity, rr=rr,
        spatial_gradient=spatial_gradient, dissipation_options=dissipation_options,
    )
    return result
