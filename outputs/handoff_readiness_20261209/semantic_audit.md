# Independent semantic data audit

Checks: PASS. Users/reviews/games: 1216/8907/100.

Checks independently reconstruct cohort eligibility, full history IDs, original-field fidelity, masked text, all prior seen games, first warm unseen positive targets and both opinion text views. No rows were removed, model trained, ranking metric computed or human approval supplied.

- existing_integrity_verifier: PASS
- all_frozen_file_hashes: PASS
- raw_identifier_types: PASS
- raw_feedback_types: PASS
- raw_time_bounds: PASS
- cohort_view_exact_ids: PASS
- cohort_source_field_fidelity: PASS
- cohort_reconstructed_from_train_and_source_only: PASS
- quality_flags_match_actual_text: PASS
- validation_history_exact_ids: PASS
- validation_source_fidelity_and_text_mask: PASS
- validation_seen_masks_include_all_prior_negative_and_prestudy_items: PASS
- validation_first_eligible_warm_unseen_positive_target: PASS
- validation_opinion_exact_eligible_ids: PASS
- test_history_exact_ids: PASS
- test_source_fidelity_and_text_mask: PASS
- test_seen_masks_include_all_prior_negative_and_prestudy_items: PASS
- test_first_eligible_warm_unseen_positive_target: PASS
- test_opinion_exact_eligible_ids: PASS
